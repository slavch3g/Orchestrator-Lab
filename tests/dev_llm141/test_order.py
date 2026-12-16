"""Offline completion/interruption signals retain their actual arrival order."""
from copy import deepcopy
from unittest.mock import Mock, patch
import unittest

import test_s0
from s0_contract import EvidenceError, assess_run


class OrderTests(unittest.TestCase):
    def setUp(self):
        self.h = test_s0.ClientTests("test_full_native_mapping_unknowns_history_and_explicit_transport")
        self.h.setUp()
        self.addCleanup(self.h.doCleanups)
        self.client, self.rpc = self.h.client, self.h.rpc

    def first(self, idle_first):
        complete, idle = self.h.complete, self.h.idle
        def signals(turn, state):
            if idle_first:
                idle()
            else:
                complete(turn, state)
            self.assertEqual(self.client.active, turn)
            with self.assertRaises(EvidenceError):
                self.client.activate("too-early", resume=True)
            if idle_first:
                complete(turn, state)
            else:
                idle()
        with patch.object(self.h, "complete", side_effect=signals), patch.object(self.h, "idle"):
            self.h.first()
        self.assertIsNone(self.client.active)

    def settle(self):
        self.client.observe({"method": "item/completed", "params": {"threadId": "native-thread",
            "turnId": "native-2", "item": {"type": "dynamicToolCall", "id": "wait-call",
            "tool": "wait_action", "status": "failed"}}})

    def history(self):
        self.rpc.history = [{"id": "native-1", "startedAt": 100, "status": "completed"},
                            {"id": "native-2", "startedAt": 200, "status": "interrupted"}]

    def run_orders(self, first_idle, stop_idle):
        self.first(first_idle)
        self.h.second(); self.client.interrupt()
        first_signal = self.h.idle if stop_idle else lambda: self.h.complete("native-2", "interrupted")
        second_signal = (lambda: self.h.complete("native-2", "interrupted")) if stop_idle else self.h.idle
        first_signal()
        self.assertEqual(self.client.active, "native-2")
        self.settle()
        with self.assertRaises(EvidenceError):
            self.client.release()
        second_signal()
        self.assertIsNone(self.client.active)
        self.history()
        captured = deepcopy(self.client.record["events"])
        for turn, idle_first in (("native-1", first_idle), ("native-2", stop_idle)):
            events = [e for e in captured if e["turn"] == turn and e["type"] in ("idle", "terminal")]
            self.assertEqual([e["type"] for e in events], ["idle", "terminal"] if idle_first else ["terminal", "idle"])
            self.assertLessEqual(events[0]["occurred_at"], events[1]["occurred_at"])
        self.client.release()
        self.assertEqual(self.client.record["events"][:len(captured)], captured)
        self.assertEqual(self.client.assess()["verdict"], "PASS")
        self.assertFalse(self.client.halted)

    def test_terminal_first_completion_terminal_first_interruption(self):
        self.run_orders(False, False)

    def test_idle_first_completion_terminal_first_interruption(self):
        self.run_orders(True, False)

    def test_terminal_first_completion_idle_first_interruption(self):
        self.run_orders(False, True)

    def test_idle_first_completion_idle_first_interruption(self):
        self.run_orders(True, True)

    def test_action_settlement_after_both_signals_is_still_required(self):
        self.h.first(); self.h.second(); self.client.interrupt()
        self.h.idle(); self.h.complete("native-2", "interrupted")
        self.history()
        with self.assertRaises(EvidenceError):
            self.client.release()
        self.settle(); self.client.release()
        self.assertEqual(self.client.assess()["verdict"], "PASS")

    def test_missing_terminal_is_not_inferred_from_completed_history(self):
        self.client.create(); self.client.activate("assignment-one"); self.h.start_event("native-1")
        self.h.idle()
        self.rpc.history = [{"id": "native-1", "startedAt": 100, "status": "completed"}]
        with self.assertRaises(EvidenceError):
            self.client.activate("assignment-two", resume=True)
        self.assertEqual(self.client.active, "native-1")
        self.assertFalse(any(m == "thread/turns/list" for m, _ in self.rpc.calls))
        self.assertEqual(assess_run(self.client.record, self.client.history.read)["verdict"], "HOLD")

    def test_missing_idle_does_not_clear_active_or_allow_resume(self):
        with patch.object(self.h, "idle"):
            self.h.first()
        self.assertEqual(self.client.active, "native-1")
        with self.assertRaises(EvidenceError):
            self.client.activate("assignment-two", resume=True)
        self.assertFalse(any(m == "thread/resume" for m, _ in self.rpc.calls))

    def test_wait_for_missing_signal_has_one_absolute_deadline(self):
        self.client.create(); self.client.activate("assignment-one"); self.h.start_event("native-1")
        self.h.idle()
        self.rpc.pump = Mock()  # Unrelated deliveries cannot reset the deadline.
        with patch("s0_client.time.monotonic", side_effect=[0, 0, 31]), self.assertRaises(EvidenceError):
            self.client.wait_stopped(timeout=30)
        self.assertTrue(self.client.halted)
        self.rpc.pump.assert_called_once_with(30)

    def test_idle_before_interrupt_does_not_prove_an_active_interruption(self):
        self.h.first(); self.h.second(); self.h.idle()
        with self.assertRaises(EvidenceError):
            self.client.interrupt()
        self.assertFalse(any(m == "turn/interrupt" for m, _ in self.rpc.calls))

    def test_foreign_idle_turn_conflicts_and_holds(self):
        self.client.create(); self.client.activate("assignment-one"); self.h.start_event("native-1")
        with self.assertRaises(EvidenceError):
            self.client.observe({"method": "thread/status/changed", "params": {
                "threadId": "native-thread", "turnId": "foreign", "status": {"type": "idle"}}})
        self.assertTrue(self.client.halted)

    def test_conflicting_terminal_after_both_signals_holds(self):
        self.first(True)
        with self.assertRaises(EvidenceError):
            self.h.complete("native-1", "interrupted")
        self.assertTrue(self.client.halted)

    def test_duplicate_idle_does_not_supply_the_missing_terminal(self):
        self.client.create(); self.client.activate("assignment-one"); self.h.start_event("native-1")
        self.h.idle(); self.h.idle()
        self.assertEqual(self.client.active, "native-1")
        self.assertEqual(sum(e["type"] == "idle" for e in self.client.record["events"]), 1)

    def remove_stop_evidence(self, turn, kind):
        self.run_orders(True, True)
        self.client.record["events"] = [e for e in self.client.record["events"]
                                        if not (e["turn"] == turn and e["type"] == kind)]
        self.assertEqual(self.client.assess()["verdict"], "HOLD")

    def test_completed_history_cannot_replace_the_first_terminal(self):
        self.remove_stop_evidence("native-1", "terminal")

    def test_completed_history_cannot_replace_the_first_idle(self):
        self.remove_stop_evidence("native-1", "idle")

    def test_interrupted_history_cannot_replace_the_second_terminal(self):
        self.remove_stop_evidence("native-2", "terminal")

    def test_interrupted_history_cannot_replace_the_second_idle(self):
        self.remove_stop_evidence("native-2", "idle")


if __name__ == "__main__":
    unittest.main()
