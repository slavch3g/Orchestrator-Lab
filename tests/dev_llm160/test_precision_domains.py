"""QA2 F1/F2: source precision and calibration scope, with real-order controls."""

from copy import deepcopy
import unittest

from support import assess, load
from s0_timing import ClockChecks

qa = load("dev160_qa_timing_sources", "qa_llm160/support.py")


def event(source, kind):
    return next(e for e in source[0]["events"] if e["assignment"] == "synthetic-a3" and e["type"] == kind)


def set_native(source, value):
    event(source, "started")["payload"]["native_started_at"] = value
    source[0]["timing_sources"]["native_frames"][2]["params"]["turn"]["createdAt"] = value
    source[2][("after", "synthetic-q", "last")]["turns"][0]["started_at"] = value


def quantized(contested, calibration, delay, receipt=131):
    source = qa.handoff_sources(contested, 0, delay)
    r, _, history = source
    meta = r["timing_sources"]
    meta["clocks"]["history"] = meta["clocks"]["runtime"]
    if calibration == "unknown":
        del meta["clock_offset_seconds"]
    # Actual synthetic start 131.750, source floor 131, local notification
    # 131.750 + delay. These are separate inputs, never rewritten by assessment.
    old = event(source, "started")
    reservation = deepcopy(old["payload"]["reservation_receipt"])
    reservation["received_at"] = receipt
    emitted, frame = qa.observed_start(r["scope"], r["assignments"][2], 131, 131.75 + delay, reservation)
    r["events"][r["events"].index(old)] = emitted
    meta["native_frames"][2] = frame
    history[("after", "synthetic-q", "last")]["turns"][0]["started_at"] = 131
    return source


def founder(offset, calibration=True):
    source = qa.command_sources(0)
    for key in ("measured_start", "measured_end"):
        source[0][key] += offset
    for key in ("start_time", "status_time"):
        source[0]["chatgpt"][key] += offset
    source[0]["status"]["observed_at"] += offset
    if not calibration:
        del source[0]["timing_sources"]["clock_offset_seconds"]
    return source


class PrecisionDomainChecks(unittest.TestCase):
    def held(self, source, kind="handoff", reason=None):
        result = assess(source, kind)
        self.assertEqual(result["verdict"], "HOLD")
        self.assertEqual(result["warnings"], [])
        if reason:
            self.assertEqual(result["hold_reason"], reason)

    def test_eight_original_quantized_native_cases_pass_with_unknown_exact_latency(self):
        for contested in (False, True):
            for calibration in ("declared", "unknown"):
                for delay in (0, .125):
                    with self.subTest(contested=contested, calibration=calibration, delay=delay):
                        source = quantized(contested, calibration, delay)
                        del source[0]["timing_sources"]["receipt_delay_seconds"]
                        result = assess(source)
                        self.assertEqual((result["verdict"], result["starts"], result["qa_resumes"]), ("PASS", 3, 1))
                        order = next(d for d in result["warnings"] if d["comparison"] == "request_native_start")
                        self.assertEqual(order["reason"], "native_precision_overlap")
                        self.assertEqual(order["signed_delta_seconds"], -.5)
                        self.assertEqual(order["after_precision_seconds"], 1)
                        self.assertEqual(order["native_interval_end_exclusive"], 132)
                        native = [d for d in result["timing"] if d["comparison"] == "native_start_receipt"][-1]
                        self.assertIsNone(native["latency_seconds"])
                        self.assertEqual(native["latency_upper_bound_seconds"], .75 + delay)
                        self.assertEqual(native["latency_lower_bound_seconds"], 0)

    def test_fractional_reservation_in_the_same_native_second_needs_the_full_chain(self):
        for contested in (False, True):
            for receipt in (131.25, 131.5):
                source = quantized(contested, "declared", .125, receipt)
                result = assess(source)
                self.assertEqual(result["verdict"], "PASS")
                order = next(d for d in result["warnings"] if d["comparison"] == "reservation_native_start")
                self.assertEqual(order["reason"], "native_precision_overlap")
                for mutation in ("receipt", "history", "request"):
                    negative = deepcopy(source)
                    if mutation == "receipt":
                        del event(negative, "started")["payload"]["reservation_receipt"]
                    elif mutation == "history":
                        negative[2][("after", "synthetic-q", "last")]["turns"][0]["started_at"] = 130
                    else:
                        event(negative, "request")["payload"]["winner"] = "synthetic-foreign"
                    self.held(negative)

    def test_quantization_does_not_extend_any_precise_local_order(self):
        for contested in (False, True):
            for calibration in ("declared", "unknown"):
                source = quantized(contested, calibration, .125)
                self.assertEqual(assess(source)["verdict"], "PASS")
                for received in (131.51, 131.9):
                    negative = deepcopy(source)
                    event(negative, "started")["payload"]["reservation_receipt"]["received_at"] = received
                    # Preserve a later notification to isolate the request gate.
                    event(negative, "started")["time"] = 132.125
                    del negative[0]["timing_sources"]["receipt_delay_seconds"]
                    self.held(negative, reason="reservation_after_request")
                negative = deepcopy(source)
                event(negative, "request")["payload"]["requested_at"] = 131.876
                self.held(negative, reason="request_after_start")

    def test_native_interval_exclusive_end_and_precise_native_reversal_hold(self):
        for contested in (False, True):
            for calibration in ("declared", "unknown"):
                source = quantized(contested, calibration, .125)
                del source[0]["timing_sources"]["receipt_delay_seconds"]
                self.assertEqual(assess(source)["verdict"], "PASS")
                # [130.5,131.5) is entirely before request 131.5.
                negative = deepcopy(source)
                set_native(negative, 130.5)
                self.held(negative, reason="native_start_before_request")
                negative = deepcopy(source)
                negative[0]["timing_sources"]["native_precision_seconds"] = 0
                set_native(negative, 131.4)
                self.held(negative, reason="native_start_before_request")
                negative = deepcopy(source)
                event(negative, "started")["time"] = 130.999
                self.held(negative)

    def test_latency_uses_independent_capture_delay_or_reports_quantization_bounds(self):
        for delay in (0, .125):
            source = quantized(False, "declared", delay)
            result = assess(source)
            self.assertEqual(result["verdict"], "PASS")
            native = [d for d in result["timing"] if d["comparison"] == "native_start_receipt"][-1]
            self.assertEqual(native["latency_seconds"], delay)
            self.assertEqual(native["latency_basis"], "capture_receipt_delay")
            self.assertEqual(native["quantization_residual_seconds"], .75)
            source[0]["timing_sources"]["receipt_delay_seconds"] = 2
            self.held(source)

    def test_overlapping_native_precision_without_causal_proof_never_establishes_order(self):
        source = quantized(False, "declared", .125)
        clocks = ClockChecks(source[0], [])
        self.assertFalse(clocks.ordered(131.5, 131, "runtime", "native", "request_native_start"))
        for value in (True, None, "1", -1, 2, .5, float("nan"), float("inf")):
            negative = deepcopy(source)
            negative[0]["timing_sources"]["native_precision_seconds"] = value
            self.held(negative)

    def test_independent_founder_clocks_with_unrelated_runtime_calibration_are_unknown(self):
        for offset in (0, -12, 12):
            for calibrated in (False, True):
                source = founder(offset, calibrated)
                result = assess(source, "command")
                self.assertEqual(result["verdict"], "PASS")
                windows = [d for d in result["timing"] if d["comparison"] in
                           ("window_start", "window_end", "status_response", "history_window_start", "history_window_end")]
                self.assertTrue(windows)
                self.assertTrue(all(d["calibration_known"] is False and d["clock_delta_seconds"] is None for d in windows))
                self.assertTrue(all(d["supporting_proof"] and d["warning"] == "clock_disagreement" for d in windows))
                claimed = next(d for d in result["timing"] if d["comparison"] == "claim_receipt")
                self.assertEqual(claimed["calibration_known"], calibrated)

    def test_founder_unknown_clock_does_not_waive_claim_status_history_or_service_order(self):
        for offset in (-12, 12):
            source = founder(offset)
            self.assertEqual(assess(source, "command")["verdict"], "PASS")
            for mutation in ("receipt", "oauth", "status", "history", "service"):
                negative = deepcopy(source)
                if mutation == "receipt":
                    del negative[0]["timing_sources"]["claim_ack"]["sent_at"]
                elif mutation == "oauth":
                    negative[0]["chatgpt"]["oauth"] = False
                elif mutation == "status":
                    negative[0]["status"]["result"] = "synthetic-other"
                elif mutation == "history":
                    negative[2][("after", "new-thread", None)]["turns"] = []
                else:
                    next(e for e in negative[0]["events"] if e["type"] == "pending")["time"] = 103.001
                self.held(negative, "command")

    def test_only_clock_aliases_of_the_calibrated_pair_inherit_calibration(self):
        source = founder(12)
        clocks = ClockChecks(source[0], [])
        self.assertTrue(clocks.comparable("service", "runtime"))
        self.assertTrue(clocks.comparable("daemon", "runtime"))
        self.assertFalse(clocks.comparable("founder", "service"))
        self.assertFalse(clocks.comparable("native", "runtime"))
        source[0]["timing_sources"]["clocks"]["chatgpt"] = "service-wall"
        self.held(source, "command")
        source = quantized(False, "declared", .125)
        source[0]["timing_sources"]["clocks"]["history"] = "service-wall"
        self.assertTrue(ClockChecks(source[0], []).comparable("native", "runtime"))


if __name__ == "__main__":
    unittest.main()
