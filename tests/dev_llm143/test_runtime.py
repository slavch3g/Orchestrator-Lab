from copy import deepcopy
from hashlib import sha256
import json
import tempfile
import unittest

from support import SCOPE
from s0_contract import CORE_OPERATIONS, MODEL
from s0_handoff_runtime import FixtureVerifier, HandoffRuntime, ScopedHelper
from s0_handoff_service import BINDINGS, canonical, digest


class HelperDouble:
    def __init__(self):
        self.submitted, self.receipts = False, []

    def call(self, operation, arguments):
        self.submitted = True
        self.receipts.append({"comment": "synthetic-return"})
        return {"comment": "synthetic-return"}


class RPC:
    def __init__(self, early=False, idle_first=False):
        self.authority = {"issue": "LLM-143", "attempt": SCOPE["attempt"], "explicit_trial": True,
            "revision": "synthetic-revision", "reference": "synthetic-authority", "schema_sha256": "synthetic-schema",
            "initial_comment_url": "https://linear.app/synthetic/issue/SYNTHETIC-143#comment-synthetic-start"}
        self.handler = lambda frame: None
        self.frames, self.calls, self.replies = [], [], []
        self.early, self.idle_first, self.number, self.thread = early, idle_first, 0, None

    def frame(self, method, params, number=None):
        value = {"method": method, "params": {"threadId": self.thread, **params}}
        if number is not None:
            value["id"] = number
        return value

    def call(self, method, params):
        self.calls.append((method, deepcopy(params)))
        if method == "model/list":
            return {"data": [{"id": MODEL, "model": MODEL, "supportedReasoningEfforts":
                [{"reasoningEffort": "high"}, {"reasoningEffort": "medium"}]}], "nextCursor": None}
        if method == "thread/start":
            self.thread = "synthetic-q" if self.number == 0 else "synthetic-p"
            self.handler(self.frame("thread/started", {"thread": {"id": self.thread}}))
            self.handler(self.frame("thread/status/changed", {"status": {"type": "idle"}}))
            return {"thread": {"id": self.thread}, "model": MODEL}
        if method == "thread/resume":
            self.thread = params["threadId"]
            return {"thread": {"id": self.thread}, "model": MODEL}
        if method == "turn/start":
            self.number += 1
            turn = f"synthetic-turn-{self.number}"
            start = self.frame("turn/started", {"turn": {"id": turn, "status": "inProgress"}})
            if self.early:
                self.handler(start)
            else:
                self.frames.append(start)
            self.frames.append(self.frame("item/tool/call", {"turnId": turn, "tool": "fixture_tool",
                "arguments": {"operation": "handoff", "arguments": {}}}, self.number + 100))
            self.frames.append(self.frame("thread/tokenUsage/updated", {"turnId": turn,
                "tokenUsage": {"last": {"inputTokens": 12, "outputTokens": 5}, "total": {"inputTokens": 9999}}}))
            terminal = self.frame("turn/completed", {"turn": {"id": turn, "status": "completed", "durationMs": 1500}})
            idle = self.frame("thread/status/changed", {"status": {"type": "idle"}})
            self.frames.extend([idle, terminal] if self.idle_first else [terminal, idle])
            return {"turn": {"id": turn}}
        raise AssertionError(method)

    def pump(self, timeout):
        self.handler(self.frames.pop(0))

    def reply(self, number, value):
        self.replies.append((number, value))


def intent(index):
    return {**{k: SCOPE[k] for k in BINDINGS}, "id": f"synthetic-intent-{index}",
        "assignment": f"synthetic-a{index}", "session": "synthetic-p" if index == 1 else "synthetic-q",
        "role": "PLAN" if index == 1 else "QA", "thread": "synthetic-q" if index == 2 else None,
        "resume": index == 2, "winner": "synthetic-comment" if index else None,
        "comment_url": "https://linear.app/synthetic/issue/SYNTHETIC-143#comment-synthetic-comment",
        "digest": "f" * 64, "model": MODEL, "effort": "medium" if index == 1 else "high"}


class RuntimeChecks(unittest.TestCase):
    def actor(self, rpc, events):
        cwd = tempfile.TemporaryDirectory()
        self.addCleanup(cwd.cleanup)
        schema = "{}"
        facts = {"version": "synthetic-version", "schema": schema, "schema_sha256": sha256(schema.encode()).hexdigest(),
            "operations": list(CORE_OPERATIONS), "account_mode": "chatgpt", "ordinary_usage_allowed": True}
        return HandoffRuntime(rpc, facts, authority=rpc.authority, scope=SCOPE, private_cwd=cwd.name,
                              helper_factory=lambda i: HelperDouble(), emit=events.append, clock=lambda: 100)

    def test_native_orders_and_initial_idle_preserve_three_starts_and_retained_qa(self):
        for early in (False, True):
            for idle_first in (False, True):
                with self.subTest(early=early, idle_first=idle_first):
                    rpc, events = RPC(early, idle_first), []
                    actor = self.actor(rpc, events)
                    results = []
                    for index in range(3):
                        receipt = actor(intent(index))
                        settled = actor.pump_until_settled()
                        self.assertEqual(receipt["turn"], settled["turn"])
                        results.append(settled)
                    self.assertEqual(results[0]["thread"], results[2]["thread"])
                    self.assertNotEqual(results[0]["thread"], results[1]["thread"])
                    self.assertEqual(results[2]["usage"], {"inputTokens": 12, "outputTokens": 5})
                    self.assertEqual(results[2]["duration"], 1.5)
                    turns = [p for m, p in rpc.calls if m == "turn/start"]
                    self.assertEqual([p["effort"] for p in turns], ["high", "medium", "high"])
                    self.assertEqual(sum(m == "thread/start" for m, p in rpc.calls), 2)
                    self.assertEqual(sum(m == "thread/resume" for m, p in rpc.calls), 1)
                    self.assertEqual(sum(e["type"] == "started" for e in events), 3)
                    self.assertEqual(len(rpc.replies), 3)
                    with self.assertRaises(ValueError):
                        actor(intent(2))

    def test_runtime_requires_separate_trial_authority(self):
        rpc = RPC()
        rpc.authority["explicit_trial"] = False
        with self.assertRaises(ValueError):
            self.actor(rpc, [])
        self.assertEqual(rpc.calls, [])

    def test_missing_addressed_comment_prevents_turn_start(self):
        rpc = RPC()
        del rpc.authority["initial_comment_url"]
        actor = self.actor(rpc, [])
        with self.assertRaises(ValueError):
            actor(intent(0))
        self.assertFalse(any(m == "turn/start" for m, p in rpc.calls))
        self.assertTrue(actor.held)

    def test_foreign_turn_and_reroute_cannot_settle_current_assignment(self):
        rpc = RPC()
        actor = self.actor(rpc, [])
        actor(intent(0))
        for method, params in (("turn/completed", {"turn": {"id": "synthetic-foreign", "status": "completed"}}),
                               ("model/rerouted", {})):
            with self.assertRaises(ValueError):
                actor.observe(rpc.frame(method, params))


class FixtureDouble:
    def __init__(self, initial):
        self.fixture, self.author = SCOPE["fixture"], SCOPE["author"]
        self.value = {"id": self.fixture, "document": {"brief": deepcopy(initial)},
            "state": {"id": "synthetic-state", "name": "In Progress"}, "milestone": {"id": "synthetic-milestone"},
            "labels": [{"id": "synthetic-idle", "name": "Idle", "parent": {"name": "Agent phase"}},
                       {"id": "synthetic-planned", "name": "Planned", "parent": None}]}
        self.comments, self.writes, self.phases = {}, [], []

    def read(self):
        return deepcopy(self.value)

    def phase(self, phase):
        self.phases.append(phase)
        self.value["labels"][0]["name"] = phase
        return self.read()

    def update(self, fields):
        self.writes.append(deepcopy(fields))
        self.value["document"] = json.loads(fields["description"])

    def post_comment(self, body):
        identifier = "synthetic-comment-" + str(len(self.comments))
        self.comments[identifier] = {"id": identifier, "body": body, "author": self.author, "issue": self.fixture}
        return identifier

    def read_comment(self, identifier):
        return deepcopy(self.comments[identifier])


class HelperChecks(unittest.TestCase):
    def helper(self, index=0, competing=False):
        initial = {"tie_break": None, "items": ["alpha", "beta"]}
        corrected = {**initial, "tie_break": "lexical ascending"}
        linear = FixtureDouble(initial)
        verifier = FixtureVerifier(linear, initial=initial, corrected=corrected,
            time_minutes=8, xyz=[3, 2, 3], permissions=["synthetic-fixture-only"])
        calls = []
        def request(method, path, json, bearer):
            calls.append({"body": deepcopy(json), "bearer": bearer})
            if path.endswith("helper_authorize"):
                return {"status": 200, "body": {"authorized": True, **json}}
            return {"status": 200, "body": {"registered": True, "digest": json["digest"],
                "receipt": {"id": "synthetic-receipt", "comment": json["comment"]}}}
        value = intent(index)
        if index:
            linear.comments["synthetic-comment"] = {"id": "synthetic-comment", "body": "synthetic addressed body",
                "author": linear.author, "issue": linear.fixture}
            value["digest"] = digest("synthetic addressed body")
        helper = ScopedHelper(intent=value, scope=SCOPE, linear=linear, request=request,
            credential=lambda a: "synthetic-assignment-secret", references={name: lambda: "synthetic reference"
                for name in ("issue", "role", "governance")}, verifier=verifier, competing_returns=competing)
        return helper, linear, calls

    def activate(self, helper):
        for name in ("issue", "role", "governance"):
            helper.call("read_reference", {"reference": name})
        if helper.intent["winner"]:
            helper.call("read_handoff", {})
        helper.call("activate", {})

    def test_helper_keeps_bearer_outside_model_results_and_waits_before_posting(self):
        helper, linear, calls = self.helper()
        self.activate(helper)
        returned = helper.call("handoff", {"evidence": ["synthetic-evidence"], "rule_example": None})
        self.assertEqual(linear.phases, ["Verifying", "Idle"])
        self.assertEqual(calls[0]["bearer"], "synthetic-assignment-secret")
        self.assertNotIn("synthetic-assignment-secret", canonical(returned))
        self.assertEqual(calls[-1]["body"]["digest"], digest(linear.comments[returned["comment"]]["body"]))

    def test_no_fixture_mutation_before_governance_and_activation(self):
        helper, linear, _ = self.helper()
        with self.assertRaises(ValueError):
            helper.call("handoff", {"evidence": ["synthetic-ref"], "rule_example": None})
        self.assertEqual(linear.phases, [])
        self.assertEqual(linear.comments, {})

    def test_only_plan_may_apply_the_single_approved_rule_change(self):
        helper, linear, _ = self.helper(1)
        self.activate(helper)
        returned = helper.call("revise_rule", {"tie_break": helper.verifier.corrected["tie_break"],
            "reassessment": helper.verifier.reassessment})
        self.assertEqual(returned["revision"], digest(canonical(helper.verifier.corrected)))
        self.assertEqual(len(linear.writes), 1)
        helper, linear, _ = self.helper(0)
        self.activate(helper)
        with self.assertRaises(ValueError):
            helper.call("revise_rule", {"tie_break": helper.verifier.corrected["tie_break"],
                "reassessment": helper.verifier.reassessment})
        self.assertEqual(linear.writes, [])

    def test_two_genuine_plan_returns_require_explicit_competing_helper(self):
        helper, linear, calls = self.helper(1, competing=True)
        self.activate(helper)
        helper.call("revise_rule", {"tie_break": helper.verifier.corrected["tie_break"],
            "reassessment": helper.verifier.reassessment})
        for evidence_ref in ("synthetic-evidence-a", "synthetic-evidence-b"):
            helper.call("handoff", {"evidence": [evidence_ref], "rule_example": None})
        actual = [c for c in linear.comments.values() if c["id"] != "synthetic-comment"]
        self.assertEqual(len(actual), 2)
        self.assertEqual(len({digest(c["body"]) for c in actual}), 2)
        self.assertEqual(sum("digest" in c["body"] for c in calls), 2)
        with self.assertRaises(ValueError):
            helper.call("handoff", {"evidence": ["synthetic-third"], "rule_example": None})

    def test_uncertain_write_is_never_repeated(self):
        helper, linear, _ = self.helper()
        self.activate(helper)
        count = []
        def lost(body):
            count.append(body)
            raise OSError("synthetic lost write acknowledgment")
        linear.post_comment = lost
        for _ in range(2):
            with self.assertRaises((ValueError, OSError)):
                helper.call("handoff", {"evidence": ["synthetic-evidence"], "rule_example": None})
        self.assertEqual(len(count), 1)

    def test_invalid_outcome_input_has_no_linear_write_effect(self):
        helper, linear, _ = self.helper()
        self.activate(helper)
        before = linear.read()
        with self.assertRaises(ValueError):
            helper.call("handoff", {"evidence": [], "rule_example": None})
        self.assertEqual(linear.read(), before)
        self.assertEqual(linear.comments, {})

    def test_incoming_comment_must_match_the_actual_winning_digest(self):
        helper, linear, _ = self.helper(1)
        linear.comments["synthetic-comment"]["body"] += "synthetic mutation"
        with self.assertRaises(ValueError):
            helper.call("read_handoff", {})
        self.assertEqual(linear.phases, [])

    def test_revoked_helper_authority_prevents_fixture_writes(self):
        helper, linear, _ = self.helper()
        helper.request = lambda *a, **k: {"status": 403, "body": {"authorized": False}}
        with self.assertRaises(ValueError):
            self.activate(helper)
        self.assertEqual(linear.phases, [])
        self.assertEqual(linear.writes, [])
        self.assertEqual(linear.comments, {})

    def test_fixture_verifier_rejects_unbounded_delta_and_missing_reassessment(self):
        helper, linear, _ = self.helper(1)
        payload = {"sender": "PLAN", "outcome": "revalidated", "revision": digest(canonical(helper.verifier.corrected))}
        linear.value["document"] = {"brief": helper.verifier.corrected, "reassessment": {}}
        with self.assertRaises(ValueError):
            helper.verifier(payload, {"scope": SCOPE})
        with self.assertRaises(ValueError):
            FixtureVerifier(linear, initial={"tie_break": None, "extra": 1}, corrected={"tie_break": "x", "extra": 2},
                            time_minutes=1, xyz=[1, 1, 1], permissions=[])


if __name__ == "__main__":
    unittest.main()
