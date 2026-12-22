"""Independent production-boundary checks, with synthetic runtime/Linear inputs."""

from concurrent.futures import ThreadPoolExecutor
import importlib
import json
import os
from threading import Barrier, Lock
import unittest
from urllib.parse import urlsplit
from uuid import uuid4

from qa143_data import Clock, COUNTERS, SCOPE, clone, comment, digest


class HandoffChecks(unittest.TestCase):
    def setUp(self):
        # Absent code or disposable PG is a failure, never a skipped green gate.
        self.module = importlib.import_module("s0_handoff")
        self.dsn = os.environ.get("S0_QA_DATABASE_URL", "")
        parsed = urlsplit(self.dsn)
        if (os.environ.get("S0_QA_DISPOSABLE") != "1"
                or parsed.scheme not in ("postgres", "postgresql")
                or parsed.hostname not in ("localhost", "127.0.0.1", "postgres")
                or parsed.path != "/s0_qa"):
            self.fail("explicit disposable local s0_qa PostgreSQL required")
        self.namespace = "qa143_" + uuid4().hex
        self.clock, self.starts, self.comments, self.reads = Clock(), [], {}, []
        self.lock = Lock()
        self.scope = clone(SCOPE)
        self.trial = self.open_trial()
        self.addCleanup(lambda: self.trial.close(drop=True))

    def read_comment(self, identifier):
        self.reads.append(identifier)
        return clone(self.comments[identifier])

    def dispatch(self, intent):
        # Actual app-server starts are forbidden here. Capture each attempted dispatch.
        with self.lock:
            self.starts.append(clone(intent))
            number = len(self.starts)
        return {"thread": intent["thread"] or "synthetic-thread-" + intent["role"],
                "turn": f"synthetic-native-{number}", "state": "started"}

    def open_trial(self):
        return self.module.open_trial(database_url=self.dsn, namespace=self.namespace,
                                      scope=clone(self.scope), clock=self.clock,
                                      dispatch=self.dispatch, read_comment=self.read_comment,
                                      founder_token="synthetic-founder-secret",
                                      daemon_token="synthetic-daemon-secret")

    def snapshot(self, trial=None):
        return clone((trial or self.trial).snapshot())

    def safety_state(self, trial=None):
        state = self.snapshot(trial)
        # Audit/rejection records may grow; delivery/fixture effects must stay unchanged.
        return {k: state[k] for k in ("active", "version", "counters", "transitions",
                                      "launch_intents", "fixture_revision", "held")}

    def begin(self):
        result = self.trial.start("synthetic-start", bearer="synthetic-founder-secret")
        self.assertTrue(result["accepted"])
        self.trial.dispatch_ready(bearer="synthetic-daemon-secret")
        self.assertEqual(len(self.starts), 1)
        return self.snapshot()["active"]

    def settle(self, active):
        return self.trial.settle(active["assignment"], terminal="completed", idle=True,
                                 bearer="synthetic-daemon-secret")

    def put(self, active, identifier="synthetic-comment-a", **changes):
        plan = active["role"] == "PLAN"
        c = comment(assignment=active["assignment"], role=active["role"],
                    session=active["session"], recipient="QA" if plan else "PLAN",
                    outcome="revalidated" if plan else "CHANGES_REQUESTED",
                    revision="b" * 64 if plan else "a" * 64,
                    identifier=identifier, **changes)
        self.comments[identifier] = c
        return c

    def register(self, c, bearer=None, trial=None):
        bearer = self.trial.scoped_credential(c["payload"]["assignment"]) if bearer is None else bearer
        return (trial or self.trial).register(c["id"], digest(c["body"]), bearer=bearer)

    def claim(self, c, trial=None, before_claim=None):
        return (trial or self.trial).claim(c["id"], bearer="synthetic-daemon-secret",
                                          before_claim=before_claim)

    def advance_to_plan(self):
        a1 = self.begin()
        self.settle(a1)
        c = self.put(a1)
        self.assertTrue(self.register(c)["registered"])
        self.assertTrue(self.claim(c)["accepted"])
        self.trial.dispatch_ready(bearer="synthetic-daemon-secret")
        return a1, self.snapshot()["active"], c

    def unchanged_rejection(self, operation):
        before, starts = self.safety_state(), len(self.starts)
        result = operation()
        self.assertFalse(result.get("accepted", False))
        self.assertFalse(result.get("registered", False))
        self.assertTrue(result.get("reason"), "rejection needs a durable reason")
        self.assertEqual(self.safety_state(), before)
        self.trial.dispatch_ready(bearer="synthetic-daemon-secret")
        self.assertEqual(len(self.starts), starts)

    def stored_rows(self):
        import psycopg
        from psycopg import sql
        with psycopg.connect(self.dsn) as connection:
            tables = connection.execute(
                "SELECT tablename FROM pg_tables WHERE schemaname=%s", (self.namespace,)).fetchall()
            self.assertTrue(tables, "handoffs must use actual PostgreSQL persistence")
            return "\n".join(row[0] for (table,) in tables for row in connection.execute(
                sql.SQL("SELECT row_to_json(t)::text FROM {}.{} t").format(
                    sql.Identifier(self.namespace), sql.Identifier(table))))

    def test_one_founder_start_two_recipients_one_qa_resume_then_stop(self):
        a1, a2, first = self.advance_to_plan()
        self.settle(a2)
        second = self.put(a2, "synthetic-comment-b")
        self.assertTrue(self.register(second)["registered"])
        self.assertTrue(self.claim(second)["accepted"])
        self.trial.dispatch_ready(bearer="synthetic-daemon-secret")
        a3 = self.snapshot()["active"]
        self.assertEqual([x["role"] for x in self.starts], ["QA", "PLAN", "QA"])
        self.assertEqual([x["model"] for x in self.starts], ["gpt-6.1-sol"] * 3)
        self.assertEqual([x["effort"] for x in self.starts], ["high", "medium", "high"])
        self.assertEqual(a1["session"], a3["session"])
        self.assertEqual(a1["thread"], a3["thread"])
        self.assertNotEqual(a1["thread"], a2["thread"])
        self.assertEqual(len({a["assignment"] for a in (a1, a2, a3)}), 3)
        self.assertEqual(len({a["turn"] for a in (a1, a2, a3)}), 3)
        self.assertTrue(self.starts[2]["resume"])
        self.settle(a3)
        final = comment(assignment=a3["assignment"], session=a3["session"], recipient="END",
                        outcome="PASS", revision="b" * 64, identifier="synthetic-final")
        self.comments[final["id"]] = final
        self.assertTrue(self.register(final)["registered"])
        self.assertTrue(self.claim(final)["accepted"])
        self.trial.dispatch_ready(bearer="synthetic-daemon-secret")
        state = self.snapshot()
        self.assertEqual(len(self.starts), 3)
        self.assertEqual(state["counters"], {**COUNTERS, "QA>PLAN": 1})
        self.assertIsNone(state["active"])
        self.assertEqual(len(state["launch_intents"]), 3)
        self.assertIn(first["id"], self.stored_rows())

    def test_missing_registration_does_not_progress_then_matching_one_can(self):
        active = self.begin()
        self.settle(active)
        c = self.put(active)
        self.unchanged_rejection(lambda: self.claim(c))
        self.assertTrue(self.register(c)["registered"])
        self.assertTrue(self.claim(c)["accepted"])

    def test_exact_utf8_roundtrip_rejects_reserialization_and_wrong_digest(self):
        active = self.begin()
        self.settle(active)
        c = self.put(active)
        token = self.trial.scoped_credential(active["assignment"])
        # Hash the actual returned UTF-8 bytes, not a parsed/reformatted representation.
        wrong = digest(json.dumps(c["payload"], sort_keys=True))
        self.assertNotEqual(wrong, digest(c["body"]))
        self.unchanged_rejection(lambda: self.trial.register(c["id"], wrong, bearer=token))
        self.assertTrue(self.register(c)["registered"])
        self.assertIn(c["id"], self.reads)

    def test_body_mutation_after_registration_holds_without_launch(self):
        active = self.begin()
        self.settle(active)
        c = self.put(active)
        self.assertTrue(self.register(c)["registered"])
        self.comments[c["id"]]["body"] += "\nsynthetic mutation"
        starts = len(self.starts)
        self.assertFalse(self.claim(c)["accepted"])
        self.assertTrue(self.snapshot()["held"])
        self.trial.dispatch_ready(bearer="synthetic-daemon-secret")
        self.assertEqual(len(self.starts), starts)

    def test_registration_receipt_alone_cannot_bypass_preclaim_readback(self):
        active = self.begin()
        self.settle(active)
        c = self.put(active)
        self.register(c)
        self.reads.clear()
        self.assertTrue(self.claim(c)["accepted"])
        self.assertIn(c["id"], self.reads)

    def test_wrong_workflow_recipient_outcome_action_or_binding_is_rejected(self):
        active = self.begin()
        self.settle(active)
        for field in ("workflow", "recipient", "outcome", "action", "issue", "dt", "attempt",
                      "fixture", "assignment", "session", "sender", "revision", "evidence"):
            c = self.put(active, "synthetic-bad-" + field)
            c["payload"][field] = [] if field == "evidence" else "synthetic-unauthorized"
            c["body"] = "[QA → PLAN]\n" + json.dumps(c["payload"])
            self.comments[c["id"]] = c
            bearer = self.trial.scoped_credential(active["assignment"])
            with self.subTest(field=field):
                self.unchanged_rejection(lambda: self.register(c, bearer=bearer))

    def test_shared_login_or_prefix_cannot_replace_assignment_credential(self):
        active = self.begin()
        c = self.put(active)
        for token in ("", "synthetic-invalid", "synthetic-founder-secret", "synthetic-daemon-secret"):
            self.unchanged_rejection(lambda: self.register(c, bearer=token))

    def test_wrong_comment_author_or_fixture_is_rejected(self):
        active = self.begin()
        for field in ("author", "issue"):
            c = self.put(active)
            self.comments[c["id"]][field] = "synthetic-foreign"
            self.unchanged_rejection(lambda: self.register(c))

    def test_agent_credential_cannot_start_founder_work_or_claim_as_daemon(self):
        active = self.begin()
        token = self.trial.scoped_credential(active["assignment"])
        c = self.put(active)
        self.unchanged_rejection(lambda: self.trial.start("synthetic-forbidden", bearer=token))
        self.unchanged_rejection(lambda: self.trial.claim(c["id"], bearer=token))

    def test_old_credential_cannot_submit_for_new_assignment_or_reuse_qa_thread(self):
        a1, a2, first = self.advance_to_plan()
        old_token = self.trial.scoped_credential(a1["assignment"])
        second = self.put(a2, "synthetic-comment-b")
        self.unchanged_rejection(lambda: self.register(second, bearer=old_token))
        self.settle(a2)
        self.register(second)
        self.assertTrue(self.claim(second)["accepted"])
        self.trial.dispatch_ready(bearer="synthetic-daemon-secret")
        self.unchanged_rejection(lambda: self.register(first, bearer=old_token))
        self.unchanged_rejection(lambda: self.claim(first))

    def test_explicitly_revoked_current_credential_cannot_register(self):
        active = self.begin()
        c = self.put(active)
        token = self.trial.scoped_credential(active["assignment"])
        self.trial.revoke_credential(active["assignment"])
        self.unchanged_rejection(lambda: self.register(c, bearer=token))

    def test_other_attempt_credential_cannot_register_current_comment(self):
        active = self.begin()
        c = self.put(active)
        prior_namespace, prior_scope = self.namespace, self.scope
        self.namespace = "qa143_" + uuid4().hex
        self.scope = {**clone(SCOPE), "attempt": "synthetic-other-attempt"}
        other = self.open_trial()
        self.namespace, self.scope = prior_namespace, prior_scope
        try:
            self.assertTrue(other.start("synthetic-other-start", bearer="synthetic-founder-secret")["accepted"])
            other.dispatch_ready(bearer="synthetic-daemon-secret")
            token = other.scoped_credential(other.snapshot()["active"]["assignment"])
            self.unchanged_rejection(lambda: self.register(c, bearer=token))
        finally:
            other.close(drop=True)

    def test_redelivery_and_restart_preserve_claim_counter_and_launch(self):
        a1, a2, first = self.advance_to_plan()
        before, starts = self.safety_state(), len(self.starts)
        other = self.open_trial()
        try:
            for client in (self.trial, other):
                self.assertFalse(self.claim(first, trial=client)["accepted"])
                client.dispatch_ready(bearer="synthetic-daemon-secret")
            self.assertEqual(self.safety_state(other), before)
            self.assertEqual(len(self.starts), starts)
            self.assertEqual(self.snapshot(other)["counters"]["QA>PLAN"], 1)
        finally:
            other.close(drop=False)

    def test_sender_terminal_and_idle_both_required_before_recipient_dispatch(self):
        active = self.begin()
        c = self.put(active)
        self.register(c)
        self.claim(c)  # Candidate may defer claim or commit an undispatched intent.
        self.trial.dispatch_ready(bearer="synthetic-daemon-secret")
        self.assertEqual(len(self.starts), 1)
        self.trial.settle(active["assignment"], terminal="completed", idle=False,
                          bearer="synthetic-daemon-secret")
        self.trial.dispatch_ready(bearer="synthetic-daemon-secret")
        self.assertEqual(len(self.starts), 1)

    def test_two_valid_competing_comments_meet_before_one_postgres_claim(self):
        _, a2, _ = self.advance_to_plan()
        self.settle(a2)
        first = self.put(a2, "synthetic-comment-b")
        second = self.put(a2, "synthetic-comment-c", evidence=["synthetic-distinct-evidence"])
        self.assertNotEqual(digest(first["body"]), digest(second["body"]))
        self.assertTrue(self.register(first)["registered"])
        self.assertTrue(self.register(second)["registered"])
        other = self.open_trial()
        barrier, preclaim = Barrier(2, timeout=10), []

        def meet(state):
            with self.lock:
                preclaim.append(clone(state))
            barrier.wait()

        try:
            with ThreadPoolExecutor(max_workers=2) as pool:
                futures = [pool.submit(self.claim, c, client, meet)
                           for c, client in ((first, self.trial), (second, other))]
                responses = [f.result(timeout=15) for f in futures]
            self.assertEqual(len(preclaim), 2, "both submissions must validate before either claims")
            self.assertEqual(len({(p["assignment"], p["version"]) for p in preclaim}), 1)
            self.assertEqual({p["comment"] for p in preclaim}, {first["id"], second["id"]})
            self.assertEqual(sum(r["accepted"] is True for r in responses), 1)
            state = self.snapshot(other)
            intents = [x for x in state["launch_intents"] if x["role"] == "QA" and x["resume"]]
            self.assertEqual(len(intents), 1)
            winner = next(c for c, response in zip((first, second), responses) if response["accepted"])
            self.assertEqual(intents[0]["winner"], winner["id"])
            self.assertIn(intents[0]["id"], self.stored_rows())
            with ThreadPoolExecutor(max_workers=2) as pool:
                list(pool.map(lambda client: client.dispatch_ready(bearer="synthetic-daemon-secret"),
                              (self.trial, other)))
            self.assertEqual(len(self.starts), 3)
            self.assertEqual(self.snapshot()["counters"], {**COUNTERS, "QA>PLAN": 1})
            for c in (first, second):
                self.unchanged_rejection(lambda: self.claim(c))
        finally:
            other.close(drop=False)

    def test_registration_and_claim_receipts_are_durable_and_sanitized(self):
        active = self.begin()
        self.settle(active)
        c = self.put(active)
        receipt = self.register(c)
        self.assertTrue(receipt["registered"])
        self.assertEqual(receipt["digest"], digest(c["body"]))
        self.assertTrue(self.claim(c)["accepted"])
        rows = self.stored_rows()
        self.assertIn(c["id"], rows)
        self.assertIn(digest(c["body"]), rows)
        for secret in ("synthetic-founder-secret", "synthetic-daemon-secret",
                       self.trial.scoped_credential(active["assignment"])):
            self.assertNotIn(secret, rows)

    def test_two_a2_registration_receipts_persist_and_export_before_either_claim(self):
        _, a2, _ = self.advance_to_plan()
        self.settle(a2)
        first = self.put(a2, "synthetic-return-one")
        second = self.put(a2, "synthetic-return-two", evidence=["synthetic-other-evidence"])
        receipts = [self.register(c)["receipt"] for c in (first, second)]
        self.assertEqual(len({r["id"] for r in receipts}), 2)
        rows = self.stored_rows()
        for c, receipt in zip((first, second), receipts):
            self.assertTrue(receipt["persisted"])
            self.assertEqual(receipt["comment"], c["id"])
            self.assertEqual(receipt["digest"], digest(c["body"]))
            self.assertEqual(receipt["assignment"], a2["assignment"])
            self.assertEqual(receipt["version"], 2)
            for value in (receipt["id"], c["id"], digest(c["body"])):
                self.assertIn(value, rows)
        other = self.open_trial()
        try:
            exported = other.snapshot()["receipts"]
            for receipt in receipts:
                self.assertIn(receipt, exported)
        finally:
            other.close(drop=False)


class RedactionChecks(unittest.TestCase):
    def test_existing_production_sanitizer_removes_nested_private_fields(self):
        candidate = importlib.import_module("s0_contract")
        source = {"type": "handoff", "payload": {"output": "safe count 3", "usage": {"tokens": 13},
                  "authorization": "Bearer synthetic-canary", "prompt": "synthetic-raw-canary",
                  "private_reasoning": "synthetic-thought-canary", "path": "/Users/synthetic/private"}}
        clean = candidate.sanitize(source)
        serialized = json.dumps(clean)
        for canary in ("synthetic-canary", "synthetic-raw-canary", "synthetic-thought-canary",
                       "/Users/synthetic/private"):
            self.assertNotIn(canary, serialized)
        self.assertIn("safe count 3", serialized)
        self.assertIn("13", serialized)


if __name__ == "__main__":
    unittest.main()
