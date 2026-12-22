"""Causal capture, signed diagnostics and isolated source contradictions."""

from copy import deepcopy
import unittest

from support import assess, command, command_dev, handoff, handoff_dev, reserved_handoff
from s0_daemon import Poller


class SourceChecks(unittest.TestCase):
    def test_signed_diagnostics_match_unchanged_sources_at_both_boundaries(self):
        for offset in (-10, -0.10035, 0, 0.10035, 10):
            source = command(offset)
            original = deepcopy(source)
            result = assess(source, "command")
            self.assertEqual(result["verdict"], "PASS")
            delta = next(x for x in result["timing"] if x["comparison"] == "claimed_dispatch")
            self.assertAlmostEqual(delta["signed_delta_seconds"], 1 + offset)
            self.assertEqual(delta["clock_delta_seconds"], offset)
            self.assertEqual(delta["causal_delta_seconds"], 1)
            self.assertEqual(source, original)

    def test_larger_or_malformed_calibration_is_not_silently_clamped(self):
        for value in (-10.001, 10.001, True, None, "10", float("nan"), float("inf")):
            source = command()
            self.assertEqual(assess(source, "command")["verdict"], "PASS")
            source[0]["timing_sources"]["clock_offset_seconds"] = value
            self.assertEqual(assess(source, "command")["verdict"], "HOLD")

    def test_missing_or_foreign_claim_receipt_cannot_qualify_calibration(self):
        for key, value in (("event", "synthetic-other"), ("command", "synthetic-other"),
                           ("assignment", "synthetic-other"), ("accepted", False), ("clock", "server")):
            source = command(-1.10035)
            self.assertEqual(assess(source, "command")["verdict"], "PASS")
            source[0]["timing_sources"]["claim_ack"][key] = value
            self.assertEqual(assess(source, "command")["verdict"], "HOLD")
        source = command(-1.10035)
        self.assertEqual(assess(source, "command")["verdict"], "PASS")
        del source[0]["timing_sources"]["claim_ack"]
        self.assertEqual(assess(source, "command")["verdict"], "HOLD")

    def test_contradictory_dispatch_and_capture_receipts_hold(self):
        source = command()
        self.assertEqual(assess(source, "command")["verdict"], "PASS")
        dispatch = next(e for e in source[0]["events"] if e["type"] == "dispatch")
        dispatch["payload"]["claim_ack"] = {**source[0]["timing_sources"]["claim_ack"], "accepted": False}
        self.assertEqual(assess(source, "command")["verdict"], "HOLD")

    def test_actual_rpc_receipt_interval_allows_small_skew_without_invented_calibration(self):
        source = command(-1.10035)
        meta = source[0].pop("timing_sources")
        dispatch = next(e for e in source[0]["events"] if e["type"] == "dispatch")
        dispatch["payload"]["claim_ack"] = {**meta["claim_ack"], "sent_at": 101.8, "service_time": 103}
        self.assertEqual(assess(source, "command")["verdict"], "PASS")
        for key, value in (("received_at", dispatch["time"] + .1), ("service_time", 103.1),
                           ("sent_at", 105)):
            negative = deepcopy(source)
            next(e for e in negative[0]["events"] if e["type"] == "dispatch")["payload"]["claim_ack"][key] = value
            self.assertEqual(assess(negative, "command")["verdict"], "HOLD")
        # A longer real round trip with unknown calibration is not a cutoff.
        long_trip = deepcopy(source)
        next(e for e in long_trip[0]["events"] if e["type"] == "dispatch")["payload"]["claim_ack"]["sent_at"] = 90
        result = assess(long_trip, "command")
        self.assertEqual(result["verdict"], "PASS")
        self.assertTrue(result["warnings"])

    def test_native_precision_and_delay_are_reported_separately_from_clock_skew(self):
        for contested in (False, True):
            for offset in (-10, 10):
                source = handoff(contested, offset, .125)
                result = assess(source)
                self.assertEqual(result["verdict"], "PASS")
                deltas = [d for d in result["timing"] if d["comparison"] == "native_start_receipt"]
                self.assertEqual(len(deltas), 3)
                self.assertTrue(all(d["causal_delta_seconds"] is None and d["latency_seconds"] is None for d in deltas))
                self.assertTrue(all(d["reason"] == "native_history_with_unknown_calibration" for d in deltas))
                self.assertTrue(all(d["signed_delta_seconds"] == offset + .125 for d in deltas))

    def test_native_history_and_raw_notification_conflict_even_with_small_delta(self):
        for contested in (False, True):
            for target in ("history", "notification", "missing"):
                source = handoff(contested, delay=.125)
                self.assertEqual(assess(source)["verdict"], "PASS")
                if target == "history":
                    source[2][("after", "synthetic-q", "last")]["turns"][0]["started_at"] += .1
                else:
                    payload = next(e for e in source[0]["events"] if e["type"] == "started")["payload"]
                    if target == "missing":
                        del payload["native_started_at"]
                    else:
                        payload["native_started_at"] += .1
                self.assertEqual(assess(source)["verdict"], "HOLD")

    def test_same_clock_request_intent_and_terminal_constraints_stay_strict(self):
        for target in ("request", "intent", "terminal"):
            source = handoff(True, 10, .125)
            self.assertEqual(assess(source)["verdict"], "PASS")
            events = source[0]["events"]
            start = next(e for e in events if e["type"] == "started" and e["assignment"] == "synthetic-a3")
            if target == "request":
                next(e for e in events if e["type"] == "request")["payload"]["requested_at"] = start["time"] + .1
            elif target == "terminal":
                next(e for e in events if e["type"] == "terminal" and e["assignment"] == "synthetic-a3")["time"] = start["time"] - .1
            else:
                intent = next(e for e in events if e["type"] == "intent_committed" and e["assignment"] == "synthetic-a3")
                intent["time"] = next(e for e in events if e["type"] == "dispatch" and e["assignment"] == "synthetic-a3")["time"] + .1
            self.assertEqual(assess(source)["verdict"], "HOLD")

    def test_uncalibrated_handoff_needs_captured_reservation_receipts(self):
        for offset in (-10, 10):
            source = reserved_handoff(offset)
            self.assertEqual(assess(source)["verdict"], "PASS")
            last = next(e for e in source[0]["events"] if e["type"] == "started"
                        and e["assignment"] == "synthetic-a3")
            del last["payload"]["reservation_receipt"]
            self.assertEqual(assess(source)["verdict"], "HOLD")

    def test_actual_reservation_cannot_precede_local_settlement_or_conflict_with_native_start(self):
        for target in ("late", "early", "intent", "service", "predecessor"):
            source = reserved_handoff(10)
            self.assertEqual(assess(source)["verdict"], "PASS")
            last = next(e for e in source[0]["events"] if e["type"] == "started"
                        and e["assignment"] == "synthetic-a3")
            receipt = last["payload"]["reservation_receipt"]
            if target == "late":
                receipt["received_at"] = last["time"] + .1
            elif target == "early":
                receipt["received_at"] = 133.9
            elif target == "intent":
                receipt["intent"] = "synthetic-other"
            elif target == "service":
                receipt["service_time"] += .1
            else:
                receipt["predecessor"]["idle"] = False
            self.assertEqual(assess(source)["verdict"], "HOLD")


class BoundaryChecks(unittest.TestCase):
    def test_real_command_acceptance_and_poller_export_the_actual_receipt(self):
        h = command_dev.Harness()
        self.addCleanup(h.close)
        identifier = h.created()
        poller = Poller(h.trial.request, "daemon-token", command_dev.SCOPE["daemon"], h.dispatch,
                        clock=lambda: h.now - .10035)
        poller.poll_once([identifier])
        self.assertFalse(poller.held)
        events = h.status(identifier)["events"]
        claimed = next(e for e in events if e["type"] == "claimed")
        dispatch = next(e for e in events if e["type"] == "dispatch")
        receipt = dispatch["payload"]["claim_ack"]
        self.assertEqual(receipt["event"], claimed["id"])
        self.assertEqual(receipt["service_time"], claimed["time"])
        self.assertEqual(receipt["received_at"], h.now - .10035)
        self.assertEqual(receipt["sent_at"], receipt["received_at"])
        self.assertEqual(receipt["command"], identifier)
        self.assertEqual(receipt["assignment"], claimed["assignment"])
        self.assertEqual(len(h.starts), 1)
        self.assertNotIn("claim_token", receipt)

    def test_real_reservation_receipt_contains_the_persisted_settled_predecessor(self):
        h = handoff_dev.Harness()
        self.addCleanup(h.close)
        h.client.router.clock = h.clock
        active, comment, _ = h.registered()
        self.assertTrue(h.client.claim(comment["id"], "synthetic-daemon-secret")["accepted"])
        self.assertTrue(h.client.settle(active["assignment"], "completed", True, "synthetic-daemon-secret")["accepted"])
        h.client.dispatch_ready("synthetic-daemon-secret")
        captured = h.launches[-1]["reservation_receipt"]
        stored = h.client.snapshot()["launch_intents"][-1]
        self.assertEqual(captured["intent"], stored["id"])
        self.assertEqual(captured["service_time"], stored["reserved_at"])
        self.assertEqual(captured["received_at"], h.clock())
        self.assertEqual(captured["predecessor"], {k: v for k, v in
            {**active, "terminal": "completed", "idle": True}.items()
            if k in ("assignment", "thread", "turn", "terminal", "idle")})
        self.assertEqual(len(h.launches), 2)


if __name__ == "__main__":
    unittest.main()
