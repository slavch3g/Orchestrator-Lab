"""Founder v8: receipt intervals, strict local order and qualified warnings."""

from copy import deepcopy
import unittest

from support import assess, command, shared_host_handoff


OFFSETS = (0, -.10035, .10035, -10, 10, -10.001, 10.001, -12, 12)


def rpc(offset, calibration="declared"):
    source = command(offset)
    meta = source[0]["timing_sources"]
    ack = meta["claim_ack"]
    ack.update(sent_at=102.9 + offset, service_time=103, received_at=103.125 + offset)
    next(e for e in source[0]["events"] if e["type"] == "dispatch")["payload"]["claim_ack"] = deepcopy(ack)
    if calibration == "unknown":
        del meta["clock_offset_seconds"]
    elif calibration == "absent":
        del source[0]["timing_sources"]
    return source


def a3(source, kind):
    return next(e for e in source[0]["events"] if e["assignment"] == "synthetic-a3" and e["type"] == kind)


class CausalPolicyChecks(unittest.TestCase):
    def held(self, source, kind="handoff", reason=None):
        result = assess(source, kind)
        self.assertEqual(result["verdict"], "HOLD")
        self.assertEqual(result["warnings"], [])
        if reason:
            self.assertEqual(result["hold_reason"], reason)

    def test_complete_rpc_interval_at_all_offsets_separates_latency_and_calibration(self):
        for offset in OFFSETS:
            with self.subTest(offset=offset):
                source = rpc(offset)
                result = assess(source, "command")
                self.assertEqual(result["verdict"], "PASS")
                received = next(d for d in result["timing"] if d["comparison"] == "claim_receipt")
                self.assertEqual(received["raw_before"], 103)
                self.assertEqual(received["raw_after"], 103.125 + offset)
                self.assertEqual(received["clock_delta_seconds"], offset)
                self.assertEqual(received["causal_delta_seconds"], .125)
                self.assertAlmostEqual(received["round_trip_seconds"], .225)
                if offset:
                    self.assertTrue(result["warnings"])
                self.held(self.mutate_ack(source, "sent_at", 103.1 + offset), "command", "claim_before_send")

    def mutate_ack(self, source, key, value):
        source = deepcopy(source)
        source[0]["timing_sources"]["claim_ack"][key] = value
        next(e for e in source[0]["events"] if e["type"] == "dispatch")["payload"]["claim_ack"][key] = value
        return source

    def test_claim_after_receipt_and_dispatch_before_receipt_hold_on_common_timeline(self):
        for offset in OFFSETS:
            source = rpc(offset)
            self.assertEqual(assess(source, "command")["verdict"], "PASS")
            self.held(self.mutate_ack(source, "received_at", 102.95 + offset), "command", "claim_after_receipt")
            self.held(self.mutate_ack(source, "received_at", 104.001 + offset), "command", "dispatch_before_receipt")

    def test_missing_optional_calibration_does_not_invalidate_complete_rpc_proof(self):
        for calibration in ("unknown", "absent"):
            for offset in OFFSETS:
                source = rpc(offset, calibration)
                result = assess(source, "command")
                self.assertEqual(result["verdict"], "PASS")
                diagnostic = next(d for d in result["warnings"] if d["comparison"] == "claim_receipt")
                self.assertFalse(diagnostic["calibration_known"])
                self.assertIsNone(diagnostic["causal_delta_seconds"])
                self.assertEqual(diagnostic["reason"], "causal_order_with_unknown_calibration")
                dispatch = next(e for e in source[0]["events"] if e["type"] == "dispatch")
                del dispatch["payload"]["claim_ack"]["sent_at"]
                if calibration == "unknown":
                    del source[0]["timing_sources"]["claim_ack"]["sent_at"]
                self.held(source, "command", "incomplete_claim_round_trip")

    def test_historical_100_35ms_inversion_is_diagnostic_and_requires_matching_receipt(self):
        source = rpc(-1.10035)
        result = assess(source, "command")
        self.assertEqual(result["verdict"], "PASS")
        diagnostic = next(d for d in result["warnings"] if d["comparison"] == "claimed_dispatch")
        self.assertAlmostEqual(diagnostic["signed_delta_seconds"], -.10035)
        self.held(self.mutate_ack(source, "event", "synthetic-foreign"), "command")

    def test_a3_reservation_receipt_is_compared_to_actual_request_not_notification(self):
        for contested in (False, True):
            for calibration in ("declared", "unknown", "absent"):
                for delay in (0, .125):
                    for received in (131.5, 131.51, 131.9, 132.13):
                        with self.subTest(contested=contested, calibration=calibration, delay=delay, received=received):
                            source = shared_host_handoff(contested, 0, delay)
                            if calibration == "absent":
                                del source[0]["timing_sources"]
                            elif calibration == "unknown":
                                del source[0]["timing_sources"]["clock_offset_seconds"]
                            a3(source, "started")["payload"]["reservation_receipt"]["received_at"] = received
                            if received == 131.5:
                                self.assertEqual(assess(source)["verdict"], "PASS")
                            else:
                                # 132.13 also violates the earlier start gate.
                                reason = "reservation_after_request" if received < 132 else "reservation_after_start"
                                self.held(source, reason=reason)

    def test_equality_requires_the_correlated_receipt_and_unique_winning_request(self):
        for contested in (False, True):
            source = shared_host_handoff(contested)
            a3(source, "started")["payload"]["reservation_receipt"]["received_at"] = 131.5
            self.assertEqual(assess(source)["verdict"], "PASS")
            for target in ("receipt", "intent", "request", "winner"):
                negative = deepcopy(source)
                if target == "receipt":
                    del a3(negative, "started")["payload"]["reservation_receipt"]
                elif target == "intent":
                    a3(negative, "started")["payload"]["reservation_receipt"]["intent"] = "synthetic-foreign"
                elif target == "request":
                    negative[0]["events"].remove(a3(negative, "request"))
                else:
                    a3(negative, "request")["payload"]["winner"] = "synthetic-loser"
                self.held(negative)

    def test_six_former_t2_observations_each_need_complete_causal_proof(self):
        for contested in (False, True):
            for offset in (-10.001, 10.001, 12):
                with self.subTest(contested=contested, offset=offset):
                    source = shared_host_handoff(contested, offset, .125)
                    del source[0]["timing_sources"]
                    result = assess(source)
                    self.assertEqual((result["verdict"], result["starts"], result["qa_resumes"]), ("PASS", 3, 1))
                    diagnostic = next(d for d in result["warnings"] if d["comparison"] == "reservation_request")
                    self.assertEqual(diagnostic["reason"], "causal_order_with_unknown_calibration")
                    self.assertTrue(diagnostic["supporting_proof"])
                    missing = deepcopy(source)
                    del a3(missing, "started")["payload"]["reservation_receipt"]
                    self.held(missing, reason="missing_reservation_receipt")
                    contradiction = deepcopy(source)
                    a3(contradiction, "started")["payload"]["reservation_receipt"]["received_at"] = 131.51 + offset
                    self.held(contradiction, reason="reservation_after_request")

    def test_same_host_false_native_start_is_not_hidden_by_delayed_notification(self):
        for contested in (False, True):
            for calibration in ("declared", "unknown"):
                source = shared_host_handoff(contested, 12, .125)
                source[0]["timing_sources"]["native_precision_seconds"] = 0
                if calibration == "unknown":
                    del source[0]["timing_sources"]["clock_offset_seconds"]
                self.assertEqual(assess(source)["verdict"], "PASS")
                meta = source[0]["timing_sources"]
                meta.pop("receipt_delay_seconds")
                # Mutate both independent native sources, preserving equality:
                # the authoritative common-host start still precedes request.
                a3(source, "started")["payload"]["native_started_at"] = 143.4
                meta["native_frames"][2]["params"]["turn"]["createdAt"] = 143.4
                source[2][("after", "synthetic-q", "last")]["turns"][0]["started_at"] = 143.4
                self.held(source, reason="native_start_before_request")

    def test_missing_history_late_intent_or_foreign_settlement_never_gets_success_warning(self):
        for target in ("history", "intent", "predecessor", "overlap", "version", "settings"):
            source = shared_host_handoff(True, 12, .125)
            self.assertEqual(assess(source)["verdict"], "PASS")
            if target == "history":
                source[2][("after", "synthetic-q", "last")]["turns"] = []
            elif target == "intent":
                a3(source, "intent_committed")["time"] = a3(source, "dispatch")["time"] + .001
            elif target == "predecessor":
                a3(source, "started")["payload"]["reservation_receipt"]["predecessor"]["turn"] = "synthetic-foreign"
            elif target == "overlap":
                source[0]["race"]["submissions"][1]["claim_enter"] = 129
            elif target == "version":
                source[0]["race"]["submissions"][1]["receipt"]["version"] = 99
            else:
                a3(source, "request")["payload"]["requested_effort"] = "low"
            self.held(source)

    def test_malformed_calibration_and_observation_delay_remain_invalid_with_proof(self):
        for key in ("clock_offset_seconds", "receipt_delay_seconds"):
            for value in (True, None, "12", float("nan"), float("inf")):
                source = shared_host_handoff(True, 12, .125)
                source[0]["timing_sources"][key] = value
                self.held(source)


if __name__ == "__main__":
    unittest.main()
