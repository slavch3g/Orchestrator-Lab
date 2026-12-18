from copy import deepcopy
from hashlib import sha256
import json
import unittest

from s0_contract import CORE_OPERATIONS, EvidenceError
from s0_probe import ReadProbe, IndependentHistory, SOURCE_KINDS
from support import SCOPE, PAYLOAD


class RPC:
    def __init__(self, early_start=False, idle_first=False, fail=False):
        self.authority = {"issue": "LLM-142", "explicit_trial": True, "revision": "synthetic-revision",
                          "permission_digest": SCOPE["permission_digest"], "schema_sha256": "synthetic-schema",
                          "reference": "synthetic-authority"}
        self.calls, self.handler, self.replies = [], lambda frame: None, []
        self.early, self.idle_first, self.fail = early_start, idle_first, fail
        self.frames = []

    def frame(self, method, params, number=None):
        result = {"method": method, "params": {"threadId": "synthetic-thread", **params}}
        if number is not None:
            result["id"] = number
        return result

    def call(self, method, params):
        self.calls.append((method, deepcopy(params)))
        if method == "thread/start":
            self.handler(self.frame("thread/started", {"thread": {"id": "synthetic-thread"}}))
            # The installed runtime may announce initial idle before any turn.
            self.handler(self.frame("thread/status/changed", {"status": {"type": "idle"}}))
            return {"thread": {"id": "synthetic-thread"}, "model": "gpt-6.1-sol", "reasoningEffort": "high"}
        if method == "model/list":
            return {"data": [{"id": "gpt-6.1-sol", "model": "gpt-6.1-sol",
                              "supportedReasoningEfforts": [{"reasoningEffort": e} for e in ("high", "medium")]}], "nextCursor": None}
        if method == "turn/start":
            start = self.frame("turn/started", {"turn": {"id": "synthetic-turn", "status": "inProgress"}})
            if self.early:
                self.handler(start)
            else:
                self.frames.append(start)
            for n, ref in enumerate(("issue", "role", "fixture"), 1):
                self.frames.append(self.frame("item/tool/call", {"turnId": "synthetic-turn", "tool": "read_reference", "arguments": {"reference": ref}}, n))
            self.frames.append(self.frame("item/completed", {"turnId": "synthetic-turn", "item": {"type": "agentMessage", "text": json.dumps({"count": 2, "challenge": "synthetic-challenge"})}}))
            self.frames.append(self.frame("thread/tokenUsage/updated", {"turnId": "synthetic-turn", "tokenUsage": {"last": {"inputTokens": 9, "outputTokens": 4}, "total": {"inputTokens": 999}}}))
            terminal = self.frame("turn/completed", {"turn": {"id": "synthetic-turn", "status": "failed" if self.fail else "completed", "durationMs": 2000, "error": None}})
            idle = self.frame("thread/status/changed", {"status": {"type": "idle"}})
            self.frames.extend([idle, terminal] if self.idle_first else [terminal, idle])
            return {"turn": {"id": "synthetic-turn"}}
        raise AssertionError("unexpected method")

    def reply(self, number, value):
        self.replies.append((number, value))

    def pump(self, timeout):
        self.handler(self.frames.pop(0))


def probe(rpc, events):
    schema = "{}"
    facts = {"version": "synthetic-version", "schema": schema, "schema_sha256": sha256(schema.encode()).hexdigest(),
             "operations": list(CORE_OPERATIONS), "account_mode": "chatgpt", "ordinary_usage_allowed": True}
    return ReadProbe(rpc, facts, authority=rpc.authority, scope=SCOPE, private_cwd="synthetic-isolated-cwd",
                     references={"issue": "synthetic approved issue", "role": "synthetic QA role", "fixture": '{"inventory":["a","b"]}'},
                     emit=events.append, clock=lambda: 100)


def command():
    return {**PAYLOAD, "command": "synthetic-command", "attempt": "synthetic-attempt", "session": "synthetic-session", "assignment": "synthetic-assignment"}


class ProbeChecks(unittest.TestCase):
    def test_native_notification_orders_preserve_one_start_and_last_usage(self):
        for early in (False, True):
            for idle_first in (False, True):
                with self.subTest(early=early, idle_first=idle_first):
                    rpc, events = RPC(early, idle_first), []
                    actor = probe(rpc, events)
                    result = actor(command())
                    self.assertEqual(result["output"], "synthetic-challenge: 2")
                    self.assertEqual(result["duration"], 2.0)
                    self.assertEqual(result["usage"], {"inputTokens": 9, "outputTokens": 4})
                    self.assertEqual(sum(m == "turn/start" for m, _ in rpc.calls), 1)
                    self.assertEqual(sum(e["type"] == "started" for e in events), 1)
                    self.assertEqual(len(rpc.replies), 3)
                    with self.assertRaises(EvidenceError):
                        actor(command())

    def test_native_failure_is_not_a_completed_result(self):
        actor = probe(RPC(fail=True), [])
        with self.assertRaises(EvidenceError):
            actor(command())

    def test_explicit_trial_and_included_allowance_required(self):
        rpc = RPC()
        rpc.authority["explicit_trial"] = False
        with self.assertRaises(EvidenceError):
            probe(rpc, [])
        self.assertEqual(rpc.calls, [])

    def test_foreign_start_or_unresolved_reroute_holds(self):
        rpc, events = RPC(), []
        actor = probe(rpc, events)
        actor.command, actor.thread = command(), "synthetic-thread"
        for frame in (rpc.frame("turn/started", {"threadId": "foreign", "turn": {"id": "foreign-turn"}}),
                      rpc.frame("model/rerouted", {"turnId": "synthetic-turn"})):
            with self.assertRaises((ValueError, EvidenceError)):
                actor.observe(frame)

    def test_history_includes_noninteractive_archived_and_hidden_attached_threads(self):
        class Observer:
            def __init__(self):
                self.calls = []
            def call(self, method, params):
                self.calls.append((method, deepcopy(params)))
                if method == "thread/list":
                    self_outer.assertEqual(params["sourceKinds"], SOURCE_KINDS)
                    self_outer.assertIn("appServer", params["sourceKinds"])
                    ids = []
                    if params.get("attachedToThreadId") == "root" and params["archived"]:
                        ids = ["attached"]
                    elif "attachedToThreadId" not in params and not params["archived"]:
                        ids = ["root"]
                    return {"data": [{"id": t, "cwd": "synthetic-isolated-cwd"} for t in ids], "nextCursor": None}
                if method == "thread/turns/list":
                    return {"data": [{"id": "old-turn", "status": "completed", "startedAt": 50}], "nextCursor": None}
                raise AssertionError("unexpected observer method")
        self_outer, rpc = self, Observer()
        observer = IndependentHistory(rpc, "synthetic-isolated-cwd")
        observer.capture("before")
        self.assertEqual(observer.read_inventory("before", None)["threads"], ["attached", "root"])
        self.assertTrue(any(p.get("attachedToThreadId") == "root" and p["archived"] for m, p in rpc.calls if m == "thread/list"))
        self.assertEqual(observer.read_history("before", "attached", None)["turns"][0]["started_at"], 50)

    def test_missing_independent_page_never_becomes_empty_history(self):
        class Broken:
            def call(self, method, params):
                return {"data": []}  # Missing terminal pagination proof.
        observer = IndependentHistory(Broken(), "synthetic-isolated-cwd")
        with self.assertRaises(KeyError):
            observer.capture("before")
