"""Offline native error regressions through the recording observer and assessor."""
import json
from copy import deepcopy
from io import BytesIO
from types import SimpleNamespace
import unittest

import test_s0
from s0_contract import EvidenceError, EvidenceSinkError
from s0_client import StdioRPC


class NativeErrorTests(unittest.TestCase):
    def setUp(self):
        self.h = test_s0.ClientTests("test_full_native_mapping_unknowns_history_and_explicit_transport")
        self.h.setUp()
        self.addCleanup(self.h.doCleanups)
        self.h.first()
        self.h.second()
        self.client = self.h.client
        self.canary = "sk-synthetic-native-error-12345678901234567890"
        self.error = {"message": "SAFE-ERROR-MARKER " + self.canary,
                      "codexErrorInfo": "internalServerError", "additionalDetails": None,
                      "raw_prompt": "synthetic-private-prompt"}

    def notification(self, **changes):
        params = {"threadId": "native-thread", "turnId": "native-2",
                  "error": self.error, "willRetry": False}
        params.update(changes)
        self.client.observe({"method": "error", "params": params})

    def finish(self, *, terminal_error=None, history_error=None):
        self.client.interrupt()
        self.client.observe({"method": "turn/completed", "params": {"threadId": "native-thread",
            "turn": {"id": "native-2", "status": "interrupted", "error": terminal_error}}})
        self.client.observe({"method": "item/completed", "params": {"threadId": "native-thread",
            "turnId": "native-2", "item": {"type": "dynamicToolCall", "id": "wait-call",
            "tool": "wait_action", "status": "failed"}}})
        self.h.idle()
        self.h.rpc.history = [{"id": "native-1", "startedAt": 100, "status": "completed", "error": None},
            {"id": "native-2", "startedAt": 200, "status": "interrupted", "error": history_error}]
        self.client.release()
        result = self.client.assess()
        self.assertEqual(len([m for m, _ in self.h.rpc.calls if m == "turn/start"]), 2)
        encoded = json.dumps([self.h.sinks, self.client.record, list(self.client.history.snapshots.values())])
        self.assertNotIn(self.canary, encoded)
        self.assertNotIn("synthetic-private-prompt", encoded)
        self.assertNotIn(self.canary, str(self.client._seen_notifications))
        return result

    def assert_native_evidence(self, source, retry=None):
        evidence = [e for e in self.client.record["events"] if e["type"] == "error"
                    and e["payload"].get("native_source") == source]
        self.assertTrue(evidence)
        self.assertEqual(evidence[-1]["thread"], "native-thread")
        self.assertEqual(evidence[-1]["turn"], "native-2")
        self.assertEqual(evidence[-1]["payload"].get("willRetry"), retry)
        self.assertIn("SAFE-ERROR-MARKER", json.dumps(self.h.sinks))
        self.assertTrue(self.client.halted)

    def test_second_turn_error_cannot_be_erased_by_successful_cleanup(self):
        self.notification()
        self.assertEqual(self.finish()["verdict"], "HOLD")
        self.assert_native_evidence("error", False)

    def test_retry_is_evidence_not_recovery_or_permission_to_start(self):
        self.notification(willRetry=True)
        self.assertEqual(self.finish()["verdict"], "HOLD")
        self.assert_native_evidence("error", True)
        with self.assertRaises(EvidenceError):
            self.client.activate("forbidden-retry", resume=True)

    def test_terminal_only_error_holds(self):
        self.assertEqual(self.finish(terminal_error=self.error)["verdict"], "HOLD")
        self.assert_native_evidence("turn/completed")

    def test_history_only_error_holds_and_retains_sanitized_evidence(self):
        self.assertEqual(self.finish(history_error=self.error)["verdict"], "HOLD")
        row = self.client.history.read("after", "native-thread", None)["turns"][1]
        self.assertIn("SAFE-ERROR-MARKER", json.dumps(row["error"]))
        self.assertEqual(row["source"], "runtime_history")

    def test_foreign_missing_and_conflicting_error_correlation_are_explicit(self):
        for changes in ({"threadId": "foreign-thread"}, {"turnId": None}, {"turnId": "native-1"}):
            with self.subTest(changes=changes):
                self.notification(**changes)
                event = self.client.record["events"][-1]
                self.assertEqual(event["type"], "error")
                self.assertEqual(event["thread"], changes.get("threadId", "native-thread"))
                self.assertEqual(event["turn"], changes.get("turnId", "native-2"))
                if event["turn"] == "native-1":
                    self.assertEqual(event["assignment"], "assignment-one")
                else:
                    self.assertEqual(event["assignment"], "unassigned")
        self.assertEqual(self.finish()["verdict"], "HOLD")

    def test_error_sink_failure_is_sanitized_once_and_still_holds(self):
        calls = []
        def sink(value):
            calls.append(value)
            if value.get("type") == "error":
                raise OSError(self.canary)
        self.client.sink = sink
        with self.assertRaises(OSError) as exc:
            self.notification()
        self.assertNotIn(self.canary, str(exc.exception))
        self.assertEqual(len([e for e in calls if e.get("type") == "error"]), 1)
        self.assertNotIn(self.canary, json.dumps(calls))
        self.assertIn("SAFE-ERROR-MARKER", json.dumps(calls))
        self.client.sink = self.h.sinks.append
        self.assertEqual(self.finish()["verdict"], "HOLD")

    def test_clean_interrupted_control_still_passes(self):
        self.assertEqual(self.finish()["verdict"], "PASS")

    def failing_assessment_sink(self):
        attempts = []
        def sink(value):
            attempts.append(value)
            raise OSError("synthetic-private-prompt " + self.canary)
        self.client.sink = sink
        return attempts

    def test_final_assessment_capture_failure_stays_hold_after_sink_restored(self):
        self.assertEqual(self.finish()["verdict"], "PASS")
        events = deepcopy(self.client.record["events"])
        snapshots = deepcopy(self.client.history.snapshots)
        attempts = self.failing_assessment_sink()
        with self.assertRaises(EvidenceSinkError) as exc:
            self.client.assess()
        self.assertEqual(len(attempts), 1)
        self.assertNotIn(self.canary, str(exc.exception) + json.dumps(attempts))
        self.assertNotIn("synthetic-private-prompt", str(exc.exception))
        start = len(self.h.sinks)
        self.client.sink = self.h.sinks.append
        self.assert_repeated_hold(start)
        self.assertEqual(len(attempts), 1)  # Restoring capture never replays the failed write.
        self.assertEqual(self.client.record["events"], events)
        self.assertEqual(self.client.history.snapshots, snapshots)

    def test_final_assessment_capture_stays_safe_while_sink_unavailable(self):
        self.assertEqual(self.finish()["verdict"], "PASS")
        attempts = self.failing_assessment_sink()
        for index in range(2):
            with self.assertRaises(EvidenceSinkError) as exc:
                self.client.assess()  # Explicit diagnostics; no automatic retry.
            self.assertEqual(len(attempts), index + 1)
            self.assertNotIn(self.canary, str(exc.exception) + json.dumps(attempts))
            self.assertNotIn("synthetic-private-prompt", str(exc.exception))
        self.assertEqual(attempts[1]["verdict"], "HOLD")
        self.assertTrue(self.client.halted)
        self.assertFalse(self.client.ownership)
        self.assertTrue(self.client.wait.settled)
        self.client.sink = self.h.sinks.append
        self.assert_repeated_hold(len(self.h.sinks))

    def fail_initial_error_capture(self, *, pump=False):
        calls = []
        failed = []
        def sink(value):
            calls.append(value)
            if value.get("type") == "delivery" and value.get("method") == "error" and not failed:
                failed.append(True)
                raise OSError(self.canary)
        self.client.sink = sink
        if pump:
            rpc = StdioRPC.__new__(StdioRPC)
            rpc.authority, rpc.held = {"synthetic": True}, False
            rpc.sink, rpc.handler = sink, self.client.observe
            rpc.receive = lambda *args: {"method": "error", "params": {
                "threadId": "native-thread", "turnId": "native-2",
                "error": self.error, "willRetry": False}}
        with self.assertRaises(OSError) as exc:
            rpc.pump() if pump else self.notification()
        self.assertTrue(self.client.halted)
        if pump:
            self.assertTrue(rpc.held)
        self.assertEqual(len(failed), 1)
        self.assertEqual(len(calls), 1)  # No retry or fallback write after failure.
        self.assertFalse(any(e["type"] == "error" for e in self.client.record["events"]))
        encoded = str(exc.exception) + json.dumps(calls)
        self.assertNotIn(self.canary, encoded)
        self.assertNotIn("synthetic-private-prompt", encoded)
        self.client.sink = self.h.sinks.append
        return rpc if pump else None

    def assert_repeated_hold(self, start):
        for _ in range(2):
            self.assertEqual(self.client.assess()["verdict"], "HOLD")
            self.assertTrue(self.client.halted)
        verdicts = [v["verdict"] for v in self.h.sinks[start:] if "verdict" in v]
        self.assertTrue(verdicts)
        self.assertTrue(all(v == "HOLD" for v in verdicts))
        encoded = json.dumps([self.h.sinks, self.client.record])
        self.assertIn(self.client.record["safe_marker"], encoded)
        self.assertNotIn(self.canary, encoded)
        self.assertNotIn("synthetic-private-prompt", encoded)

    def test_initial_delivery_capture_failure_holds_after_shutdown_and_reassessment(self):
        self.fail_initial_error_capture()
        start = len(self.h.sinks)
        self.assertEqual(self.finish()["verdict"], "HOLD")
        self.assertFalse(self.client.ownership)
        self.assertTrue(self.client.wait.settled)
        self.assert_repeated_hold(start)

    def test_late_initial_capture_failure_through_pump_invalidates_prior_pass(self):
        previous = self.finish()
        self.assertEqual(previous["verdict"], "PASS")
        start = len(self.h.sinks)
        rpc = self.fail_initial_error_capture(pump=True)
        self.assert_repeated_hold(start)
        self.assertTrue(rpc.held)
        self.assertEqual(previous["verdict"], "PASS")  # Keep the original evidence.

    def test_stdio_call_and_pump_do_not_retry_an_observer_sink_failure(self):
        for operation in ("call", "pump"):
            with self.subTest(operation=operation):
                calls = []
                def sink(value):
                    calls.append(value)
                    if value.get("type") == "error":
                        raise OSError(self.canary)
                self.client.sink = sink
                rpc = StdioRPC.__new__(StdioRPC)
                rpc.authority, rpc.sequence, rpc.held = {"synthetic": True}, 0, False
                rpc.process = SimpleNamespace(stdin=BytesIO())
                rpc.sink, rpc.handler = sink, self.client.observe
                rpc.receive = lambda *args: {"method": "error", "params": {
                    "threadId": "native-thread", "turnId": "native-2",
                    "error": self.error, "willRetry": True}}
                with self.assertRaises(OSError) as exc:
                    rpc.call("model/list", {}) if operation == "call" else rpc.pump()
                self.assertTrue(rpc.held)
                self.assertEqual(len([v for v in calls if v.get("type") == "error"]), 1)
                self.assertNotIn(self.canary, str(exc.exception) + json.dumps(calls))
                self.assertNotIn("synthetic-private-prompt", json.dumps(calls))


if __name__ == "__main__":
    unittest.main()
