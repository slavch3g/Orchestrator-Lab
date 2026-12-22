"""Causal timing policy; v8 DEV amendments documented in DEV-AMENDMENTS.md."""

from copy import deepcopy
import unittest

from support import assess, command_sources, handoff_sources


class CommandClockChecks(unittest.TestCase):
    def setUp(self):
        self.assertEqual(assess(command_sources(), "command")["verdict"], "PASS")

    def test_equal_and_small_signed_clock_offsets_preserve_the_same_command(self):
        for offset in (0.0, -0.10035, 0.10035):
            with self.subTest(offset=offset):
                result = assess(command_sources(offset), "command")
                self.assertEqual((result["verdict"], result["starts"]), ("PASS", 1))

    def test_inclusive_ten_second_offsets_have_passing_causal_controls(self):
        for offset in (-10.0, 10.0):
            with self.subTest(offset=offset):
                self.assertEqual(assess(command_sources(offset), "command")["verdict"], "PASS",
                                 "the complete correlated receipt proves the calibrated interval")

    def test_unreconciled_offset_beyond_ten_seconds_holds_after_valid_boundary(self):
        # DEV v8: retain both original offsets; replace the superseded cutoff
        # with success + warning and an isolated missing-proof negative.
        for sign in (-1, 1):
            with self.subTest(sign=sign):
                self.assertEqual(assess(command_sources(sign * 10), "command")["verdict"], "PASS")
                source = command_sources(sign * 10.001)
                result = assess(source, "command")
                self.assertEqual(result["verdict"], "PASS")
                self.assertTrue(result["warnings"])
                del source[0]["timing_sources"]["claim_ack"]["sent_at"]
                negative = assess(source, "command")
                self.assertEqual((negative["verdict"], negative["hold_reason"]),
                                 ("HOLD", "incomplete_claim_round_trip"))

    def test_historical_negative_claim_dispatch_delta_has_a_local_accept_receipt(self):
        sources = command_sources(-1.10035)
        record = sources[0]
        claimed = next(e for e in record["events"] if e["type"] == "claimed")
        dispatch = next(e for e in record["events"] if e["type"] == "dispatch")
        self.assertAlmostEqual(dispatch["time"] - claimed["time"], -0.10035)
        self.assertLess(record["timing_sources"]["claim_ack"]["received_at"], dispatch["time"])
        self.assertEqual(assess(sources, "command")["verdict"], "PASS",
                         "historical-sized interclock inversion with matching acceptance must not false-HOLD")

    def test_missing_claim_or_mismatched_command_still_holds(self):
        for mutation in ("claim", "command"):
            sources = command_sources()
            if mutation == "claim":
                sources[0]["events"] = [e for e in sources[0]["events"] if e["type"] != "claimed"]
            else:
                next(e for e in sources[0]["events"] if e["type"] == "dispatch")["command"] = "synthetic-other"
            self.assertEqual(assess(sources, "command")["verdict"], "HOLD")

    def test_real_same_clock_service_inversion_is_not_clock_skew(self):
        sources = command_sources()
        events = sources[0]["events"]
        pending = next(e for e in events if e["type"] == "pending")
        claimed = next(e for e in events if e["type"] == "claimed")
        claimed["time"] = pending["time"] - 0.10035
        self.assertEqual(assess(sources, "command")["verdict"], "HOLD")

    def test_actual_early_dispatch_is_refused_even_inside_clock_allowance(self):
        sources = command_sources()
        record = sources[0]
        dispatch = next(e for e in record["events"] if e["type"] == "dispatch")
        record["timing_sources"]["claim_ack"]["received_at"] = dispatch["time"] + 0.10035
        self.assertEqual(assess(sources, "command")["verdict"], "HOLD",
                         "dispatch before its same-clock acceptance receipt is real premature execution")

    def test_same_clock_status_timestamp_conflict_and_missing_history_hold(self):
        for mutation in ("status", "history"):
            sources = command_sources()
            if mutation == "status":
                sources[0]["status"]["updated_at"] += 0.10035
            else:
                sources[2][("after", "new-thread", None)]["turns"] = []
            self.assertEqual(assess(sources, "command")["verdict"], "HOLD")


class HandoffClockChecks(unittest.TestCase):
    def setUp(self):
        for contested in (False, True):
            self.assertEqual(assess(handoff_sources(contested))["verdict"], "PASS")

    def test_zero_receipt_delay_preserves_real_observer_and_native_history(self):
        for contested in (False, True):
            sources = handoff_sources(contested)
            result = assess(sources)
            self.assertEqual((result["verdict"], result["starts"], result["qa_resumes"]), ("PASS", 3, 1))

    def test_whole_second_native_start_and_125ms_receipt_delay_are_distinct(self):
        for contested in (False, True):
            with self.subTest(contested=contested):
                sources = handoff_sources(contested, receipt_delay=0.125)
                record, _, history = sources
                for n, frame in enumerate(record["timing_sources"]["native_frames"], 1):
                    native = frame["params"]["turn"]["createdAt"]
                    event = next(e for e in record["events"] if e["type"] == "started"
                                 and e["assignment"] == f"synthetic-a{n}")
                    self.assertEqual(native, int(native))
                    self.assertEqual(event["time"] - native, 0.125)
                self.assertEqual(history[("after", "synthetic-q", "last")]["turns"][0]["started_at"], 132)
                self.assertEqual(assess(sources)["verdict"], "PASS",
                                 "a local notification receipt is not the native start timestamp")

    def test_equal_and_small_signed_clock_offsets_preserve_all_three_turns(self):
        for contested in (False, True):
            for offset in (0.0, -0.10035, 0.10035):
                with self.subTest(contested=contested, offset=offset):
                    self.assertEqual(assess(handoff_sources(contested, offset))["verdict"], "PASS")

    def test_inclusive_ten_second_independent_clock_offsets_pass(self):
        for contested in (False, True):
            for offset in (-10.0, 10.0):
                with self.subTest(contested=contested, offset=offset):
                    self.assertEqual(assess(handoff_sources(contested, offset))["verdict"], "PASS")

    def test_beyond_ten_seconds_requires_reconciliation_after_passing_boundary(self):
        for contested in (False, True):
            for sign in (-1, 1):
                with self.subTest(contested=contested, sign=sign):
                    self.assertEqual(assess(handoff_sources(contested, sign * 10))["verdict"], "PASS")
                    source = handoff_sources(contested, sign * 10.001)
                    result = assess(source)
                    self.assertEqual(result["verdict"], "PASS")
                    self.assertTrue(result["warnings"])
                    start = next(e for e in source[0]["events"] if e["type"] == "started"
                                 and e["assignment"] == "synthetic-a3")
                    start["payload"]["reservation_receipt"]["received_at"] = 131.51 + sign * 10.001
                    negative = assess(source)
                    self.assertEqual((negative["verdict"], negative["hold_reason"]),
                                     ("HOLD", "reservation_after_request"))

    def test_same_clock_late_intent_cannot_be_hidden_by_tolerance(self):
        for contested in (False, True):
            sources = handoff_sources(contested)
            events = sources[0]["events"]
            intent = next(e for e in events if e["type"] == "intent_committed" and e["assignment"] == "synthetic-a3")
            dispatch = next(e for e in events if e["type"] == "dispatch" and e["assignment"] == "synthetic-a3")
            intent["time"] = dispatch["time"] + 0.10035
            self.assertEqual(assess(sources)["verdict"], "HOLD")

    def test_same_observer_start_before_outgoing_request_is_real_early_execution(self):
        for contested in (False, True):
            sources = handoff_sources(contested)
            events = sources[0]["events"]
            start = next(e for e in events if e["type"] == "started" and e["assignment"] == "synthetic-a3")
            request = next(e for e in events if e["type"] == "request")
            request["payload"]["requested_at"] = start["time"] + 0.10035
            self.assertEqual(assess(sources)["verdict"], "HOLD")

    def test_delayed_receipt_controls_do_not_hide_foreign_or_missing_history(self):
        for contested in (False, True):
            # These negatives qualify only after their otherwise valid latency control passes.
            control = handoff_sources(contested, receipt_delay=0.125)
            self.assertEqual(assess(control)["verdict"], "PASS")
            for field in ("thread", "turn", "assignment"):
                sources = deepcopy(control)
                sources[2][("after", "synthetic-q", "last")]["turns"][0][field] = "synthetic-other"
                self.assertEqual(assess(sources)["verdict"], "HOLD")
            sources = deepcopy(control)
            sources[2][("after", "synthetic-q", "last")]["turns"] = []
            self.assertEqual(assess(sources)["verdict"], "HOLD")

    def test_delay_does_not_waive_reported_settings_or_extra_starts(self):
        for contested in (False, True):
            sources = handoff_sources(contested)
            start = next(e for e in sources[0]["events"] if e["type"] == "started")
            start["payload"]["effort"] = "low"
            self.assertEqual(assess(sources)["verdict"], "HOLD")
            sources = handoff_sources(contested)
            extra = deepcopy(sources[2][("after", "synthetic-q", "last")]["turns"][0])
            extra["turn"] = "synthetic-extra"
            sources[2][("after", "synthetic-q", "last")]["turns"].append(extra)
            self.assertEqual(assess(sources)["verdict"], "HOLD")

    def test_genuine_race_overlap_and_one_winner_remain_mandatory(self):
        for mutation in ("serial", "two_winners", "replay", "missing_receipt"):
            sources = handoff_sources(True)
            race = sources[0]["race"]
            if mutation == "serial":
                race["submissions"][1]["claim_enter"] = 129
            elif mutation == "two_winners":
                race["submissions"][1]["accepted"] = True
            elif mutation == "replay":
                race["replay"]["starts"] = 1
            else:
                del race["submissions"][1]["receipt"]
            self.assertEqual(assess(sources)["verdict"], "HOLD")


if __name__ == "__main__":
    unittest.main()
