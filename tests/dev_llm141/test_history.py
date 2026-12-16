"""Offline fresh-thread and independent history checks through the real client."""
from copy import deepcopy
from unittest.mock import patch
import unittest

import test_s0
from s0_contract import EvidenceError, guarded_start


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.h = test_s0.ClientTests("test_full_native_mapping_unknowns_history_and_explicit_transport")
        self.h.setUp()
        self.addCleanup(self.h.doCleanups)
        self.client, self.rpc = self.h.client, self.h.rpc
        original = self.rpc.call
        self.reject_history = False
        self.drop_after_release = False
        def call(method, params):
            if method == "thread/turns/list":
                self.rpc.calls.append((method, deepcopy(params)))
                if self.reject_history or not any(m == "turn/start" for m, _ in self.rpc.calls):
                    raise EvidenceError("synthetic unavailable history")
                rows = deepcopy(self.rpc.history)
                if self.drop_after_release and any(m == "thread/unsubscribe" for m, _ in self.rpc.calls):
                    rows = rows[1:]
                # Even the one-turn snapshot requires a second page.
                split = 1 if len(rows) > 1 else 0
                return {"data": rows[:split] if params["cursor"] is None else rows[split:],
                        "nextCursor": "last" if params["cursor"] is None else None}
            return original(method, params)
        self.rpc.call = call

    def finish(self):
        self.client.interrupt()
        self.h.complete("native-2", "interrupted")
        self.client.observe({"method": "item/completed", "params": {"threadId": "native-thread",
            "turnId": "native-2", "item": {"type": "dynamicToolCall", "id": "wait-call",
            "tool": "wait_action", "status": "failed"}}})
        self.h.idle()
        self.rpc.history = [{"id": "native-1", "startedAt": 100, "status": "completed"},
                            {"id": "native-2", "startedAt": 200, "status": "interrupted"}]

    def test_real_first_prompt_precedes_every_history_read(self):
        self.h.first()
        methods = [m for m, _ in self.rpc.calls]
        self.assertEqual(methods.count("turn/start"), 1)
        self.assertNotIn("thread/turns/list", methods)
        self.assertNotIn("before", [phase for phase, _ in self.client.history.snapshots])

    def test_paged_first_refusal_and_two_turn_history_count_the_first(self):
        self.h.first()
        guard_calls = []
        def guard(*args):
            result = guarded_start(*args)
            guard_calls.append((deepcopy(args[3]), result))
            return result
        with patch("s0_client.guarded_start", side_effect=guard):
            self.h.second()
        self.assertEqual([accepted for _, accepted in guard_calls], [False, True])
        self.assertEqual(self.client.record["refusal"]["dispatches"], 0)
        self.assertEqual(self.client.record["refusal"]["dispatch_count_before"], 1)
        self.assertEqual(self.client.record["refusal"]["dispatch_count_after"], 1)
        self.finish()
        self.client.release()
        result = self.client.assess()
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(result["starts"], [["native-thread", "native-1"], ["native-thread", "native-2"]])
        for phase in ("first", "refused", "settled", "after"):
            self.assertEqual(set(self.client.history.snapshots[(phase, "native-thread")]), {None, "last"})
        self.assertEqual(sum(m == "turn/start" for m, _ in self.rpc.calls), 2)

    def assert_resume_held(self):
        with self.assertRaises(EvidenceError):
            self.h.second()
        self.assertFalse(any(m == "thread/resume" for m, _ in self.rpc.calls))
        self.assertEqual(sum(m == "turn/start" for m, _ in self.rpc.calls), 1)
        self.assertTrue(self.client.halted)

    def test_resume_holds_on_missing_first_history(self):
        self.h.first()
        self.rpc.history = []
        self.assert_resume_held()

    def test_resume_holds_on_extra_first_history(self):
        self.h.first()
        self.rpc.history.append({"id": "unexpected", "startedAt": 150, "status": "completed"})
        self.assert_resume_held()

    def test_resume_holds_on_inconsistent_first_history(self):
        self.h.first()
        self.rpc.history[0]["status"] = "interrupted"
        self.assert_resume_held()

    def test_resume_requires_observed_completion_and_idle_before_read(self):
        self.client.create(); self.client.activate("assignment-one"); self.h.start_event("native-1")
        with self.assertRaises(EvidenceError):
            self.h.second()
        self.assertFalse(any(m == "thread/turns/list" for m, _ in self.rpc.calls))
        self.assertFalse(any(m == "thread/resume" for m, _ in self.rpc.calls))

    def test_failed_first_read_is_not_empty_and_cannot_be_retried(self):
        self.h.first()
        self.reject_history = True
        with self.assertRaises(EvidenceError):
            self.h.second()
        count = sum(m == "thread/turns/list" for m, _ in self.rpc.calls)
        self.assertTrue(self.client.halted)
        self.assertNotIn(("first", "native-thread"), self.client.history.snapshots)
        self.reject_history = False
        with self.assertRaises(EvidenceError):
            self.h.second()
        self.assertEqual(sum(m == "thread/turns/list" for m, _ in self.rpc.calls), count)

    def test_refusal_detects_an_additional_history_start(self):
        self.h.first()
        def guard(*args):
            result = guarded_start(*args)
            self.rpc.history.append({"id": "unexpected", "startedAt": 150, "status": "completed"})
            return result
        with patch("s0_client.guarded_start", side_effect=guard), self.assertRaises(EvidenceError):
            self.h.second()
        self.assertFalse(any(m == "thread/resume" for m, _ in self.rpc.calls))
        self.assertTrue(self.client.halted)

    def test_refusal_detects_a_dispatch_callback_even_without_a_new_turn(self):
        self.h.first()
        def guard(*args):
            args[-1](deepcopy(args[3]))
            return False
        with patch("s0_client.guarded_start", side_effect=guard), self.assertRaises(EvidenceError):
            self.h.second()
        self.assertEqual(self.client.record["refusal"]["dispatches"], 1)
        self.assertFalse(any(m == "thread/resume" for m, _ in self.rpc.calls))
        self.assertEqual(sum(m == "turn/start" for m, _ in self.rpc.calls), 1)

    def test_refusal_detects_an_observed_start_even_with_unchanged_history(self):
        self.h.first()
        def guard(*args):
            self.client.record["events"].append({"type": "started", "thread": "native-thread", "turn": "unexpected"})
            return False
        with patch("s0_client.guarded_start", side_effect=guard), self.assertRaises(EvidenceError):
            self.h.second()
        self.assertTrue(self.client.halted)
        self.assertFalse(any(m == "thread/resume" for m, _ in self.rpc.calls))

    def test_settlement_cannot_omit_the_first_real_turn(self):
        self.h.first(); self.h.second(); self.finish()
        self.rpc.history = self.rpc.history[1:]
        with self.assertRaises(EvidenceError):
            self.client.release()
        self.assertFalse(any(m == "thread/unsubscribe" for m, _ in self.rpc.calls))

    def test_post_release_history_cannot_omit_the_first_real_turn(self):
        self.h.first(); self.h.second(); self.finish()
        self.drop_after_release = True
        with self.assertRaises(EvidenceError):
            self.client.release()
        self.assertTrue(self.client.halted)
        self.assertFalse(any(e["type"] == "released" for e in self.client.record["events"]))

    def test_assessment_checks_first_and_refusal_evidence_again(self):
        self.h.first(); self.h.second(); self.finish(); self.client.release()
        self.assertEqual(self.client.assess()["verdict"], "PASS")
        self.client.history.snapshots[("first", "native-thread")]["last"]["turns"] = []
        self.assertEqual(self.client.assess()["verdict"], "HOLD")

    def test_assessment_rejects_nonzero_refusal_dispatch_evidence(self):
        self.h.first(); self.h.second(); self.finish(); self.client.release()
        self.client.record["refusal"]["dispatches"] = 1
        self.assertEqual(self.client.assess()["verdict"], "HOLD")


if __name__ == "__main__":
    unittest.main()
