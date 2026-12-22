"""Native/history and receiver share one clock; only the service differs."""

from copy import deepcopy
import unittest

from support import assess, handoff, shared_host_handoff


class SharedClockChecks(unittest.TestCase):
    def test_complete_clean_and_contested_controls_pass_signed_offsets_and_delays(self):
        for contested in (False, True):
            for delay in (0, .125):
                for offset in (0, -.10035, .10035, -10, 10):
                    with self.subTest(contested=contested, delay=delay, offset=offset):
                        source = shared_host_handoff(contested, offset, delay)
                        original = deepcopy(source)
                        result = assess(source)
                        self.assertEqual((result["verdict"], result["starts"], result["qa_resumes"]), ("PASS", 3, 1))
                        self.assertEqual(source, original)
                        if offset in (-10, 0, 10):
                            self.assertTrue(all(f["params"]["turn"]["createdAt"].is_integer()
                                                for f in source[0]["timing_sources"]["native_frames"]))

    def test_same_host_latency_diagnostics_never_subtract_the_service_offset(self):
        for contested in (False, True):
            for offset in (-10, -.10035, .10035, 10):
                for delay in (0, .125):
                    result = assess(shared_host_handoff(contested, offset, delay))
                    self.assertEqual(result["verdict"], "PASS")
                    native = [d for d in result["timing"] if d["comparison"] == "native_start_receipt"]
                    self.assertEqual(len(native), 3)
                    for observation in native:
                        self.assertEqual(observation["signed_delta_seconds"], delay)
                        self.assertEqual(observation["clock_delta_seconds"], 0)
                        self.assertEqual(observation["causal_delta_seconds"], delay)

    def test_negative_same_host_latency_remains_a_real_order_violation(self):
        for contested in (False, True):
            for offset in (-10, 10):
                source = shared_host_handoff(contested, offset, .125)
                del source[0]["timing_sources"]["receipt_delay_seconds"]
                self.assertEqual(assess(source)["verdict"], "PASS")
                event = next(e for e in source[0]["events"] if e["type"] == "started"
                             and e["assignment"] == "synthetic-a3")
                event["time"] = event["payload"]["native_started_at"] - .001
                self.assertEqual(assess(source)["verdict"], "HOLD")

    def test_shared_clock_never_waives_independent_history_identity_or_timestamp(self):
        for contested in (False, True):
            for field, value in (("thread", "synthetic-other"), ("turn", "synthetic-other"),
                                 ("assignment", "synthetic-other"), ("started_at", 142.001)):
                source = shared_host_handoff(contested, 10, .125)
                self.assertEqual(assess(source)["verdict"], "PASS")
                source[2][("after", "synthetic-q", "last")]["turns"][0][field] = value
                self.assertEqual(assess(source)["verdict"], "HOLD")

    def test_distinct_and_unreported_native_domains_are_not_implicitly_shared(self):
        source = handoff(True, 10, .125)
        result = assess(source)
        self.assertEqual(result["verdict"], "PASS")
        native = [d for d in result["timing"] if d["comparison"] == "native_start_receipt"]
        self.assertTrue(all(d["clock_delta_seconds"] is None and d["causal_delta_seconds"] is None for d in native))
        self.assertTrue(all(d["reason"] == "native_history_with_unknown_calibration" for d in native))
        source = shared_host_handoff(True, .10035, .125)
        self.assertEqual(assess(source)["verdict"], "PASS")
        clocks = source[0]["timing_sources"]["clocks"]
        del clocks["history"]
        clocks["runtime"] = "native"
        result = assess(source)
        self.assertEqual(result["verdict"], "PASS")
        native = [d for d in result["timing"] if d["comparison"] == "native_start_receipt"]
        self.assertTrue(all(d["calibration_known"] is False and d["latency_seconds"] is None for d in native))
        event = next(e for e in source[0]["events"] if e["type"] == "started")
        del event["payload"]["reservation_receipt"]
        self.assertEqual(assess(source)["verdict"], "HOLD")


if __name__ == "__main__":
    unittest.main()
