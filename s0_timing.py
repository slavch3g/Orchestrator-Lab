"""Private clock-source reconciliation; never changes an observed timestamp.

Optional capture calibration is evidence, not an instruction to extend a local
deadline. Callers must also reconcile identities and actual causal receipts.
"""

from decimal import Decimal
import math


SKEW_REFERENCE_SECONDS = 10  # Diagnostic reference, never an acceptance threshold.


def seconds(value):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("finite timestamp required")
    return Decimal(str(value))


class ClockChecks:
    def __init__(self, record, diagnostics):
        self.diagnostics = diagnostics
        self.sources = record.get("timing_sources")
        self.offset = Decimal(0)
        self.calibrated = False
        # Installed native history reports whole seconds. A capture can
        # explicitly establish a precise source instead; neither is a grace.
        self.native_precision = Decimal(1)
        if self.sources is not None:
            if not isinstance(self.sources, dict):
                raise ValueError("clock sources required")
            if "clock_offset_seconds" in self.sources:
                self.offset = seconds(self.sources["clock_offset_seconds"])
                self.calibrated = True
            self.diagnostics.append({"comparison": "capture_clock_calibration",
                "signed_delta_seconds": float(self.offset) if self.calibrated else None,
                "calibration_known": self.calibrated, "reference_seconds": SKEW_REFERENCE_SECONDS})
            clocks = self.sources["clocks"]
            if (not isinstance(clocks, dict) or not {"service", "runtime"} <= set(clocks)
                    or not all(isinstance(v, str) and v for v in clocks.values())):
                raise ValueError("clock provenance required")
            if self.offset and any(clocks.get(k) == clocks.get("service") for k in ("runtime", "daemon")
                                   if k in clocks):
                raise ValueError("conflicting clock calibration")
            if "receipt_delay_seconds" in self.sources and seconds(self.sources["receipt_delay_seconds"]) < 0:
                raise ValueError("invalid observation delay")
            if "native_precision_seconds" in self.sources:
                self.native_precision = seconds(self.sources["native_precision_seconds"])
                if self.native_precision not in (0, 1):
                    raise ValueError("unsupported native precision")

    def domain(self, source):
        if self.sources is not None:
            key = {"native": "history", "founder": "chatgpt"}.get(source, source)
            return self.sources["clocks"].get(key, ("unreported", source))
        return "local" if source in ("runtime", "daemon") else source

    def shift(self, source):
        # Calibration belongs to a clock, not an event role. Native history
        # declared on the receiver's clock shares its shift, so local latency
        # never acquires the service-to-host offset.
        return self.offset if self.domain(source) == self.domain("runtime") else Decimal(0)

    def native_clock(self, native_local=False):
        # Legacy command history is captured on the installed local host.
        # Explicit clock provenance takes precedence over that legacy default.
        return "runtime" if native_local and (self.sources is None
            or "history" not in self.sources["clocks"]) else "native"

    def delta(self, first, second, before, after, comparison):
        raw = seconds(second) - seconds(first)
        calibration = self.shift(after) - self.shift(before)
        reconciled = raw - calibration
        self.diagnostics.append({"comparison": comparison, "before_clock": before,
            "after_clock": after, "raw_before": first, "raw_after": second,
            "before_precision_seconds": float(self.native_precision) if before == "native" else None,
            "after_precision_seconds": float(self.native_precision) if after == "native" else None,
            "signed_delta_seconds": float(raw),
            "calibration_known": self.comparable(before, after),
            "clock_delta_seconds": float(calibration) if self.comparable(before, after) else None,
            "causal_delta_seconds": float(reconciled) if self.comparable(before, after) else None})
        return reconciled

    def comparable(self, before, after):
        a, b = self.domain(before), self.domain(after)
        calibrated_domains = {self.domain("service"), self.domain("runtime")}
        return a == b or (self.calibrated and {a, b} <= calibrated_domains)

    def ordered(self, first, second, before, after, comparison, *, proof=None):
        delta = self.delta(first, second, before, after, comparison)
        diagnostic = self.diagnostics[-1]
        if self.comparable(before, after):
            if delta < 0:
                if after == "native" and proof and delta + self.native_precision > 0:
                    # The whole-second value denotes [t, t+1), not an exact
                    # start. Only the verified causal chain resolves overlap;
                    # a bucket entirely before the request still proves failure.
                    diagnostic.update(warning="native_timestamp_quantization", reason="native_precision_overlap",
                        supporting_proof=proof, native_interval_end_exclusive=float(seconds(second) + self.native_precision))
                    return True
                return False
            if self.shift(before) != self.shift(after):
                diagnostic.update(warning="clock_disagreement", reason="verified_clock_calibration",
                                  supporting_proof=proof or "calibrated_source_order")
            return True
        if proof:
            # Only the caller's verified, edge-specific receipt can establish
            # cross-clock order. No time gap or global tolerance qualifies it.
            diagnostic.update(warning="clock_disagreement", reason="causal_order_with_unknown_calibration",
                              supporting_proof=proof)
            return True
        # Preserve strict UTC comparison for legacy captures. This path cannot
        # reconcile an inversion or qualify a missing receipt by proximity.
        return delta >= 0

    def warnings(self):
        # Call only after all identity, persistence and history checks pass.
        return [dict(d) for d in self.diagnostics if "warning" in d]

    def native_start(self, history, event, *, native_local=False, proof=None):
        native = event["payload"].get("native_started_at")
        before = self.native_clock(native_local)
        if native is None:
            # Legacy evidence has no separate native notification timestamp.
            # Retain its precision rule; calibration cannot invent that source.
            if self.sources is not None and not native_local:
                return False
            delta = abs(self.delta(history, event["time"], before, "runtime", "legacy_native_receipt"))
            if not self.comparable(before, "runtime") and native_local and proof:
                self.diagnostics[-1].update(warning="clock_disagreement", reason="native_history_with_unknown_calibration",
                                           supporting_proof=proof, latency_seconds=None)
                return True
            return delta < 1 if native_local else delta == 0
        if seconds(history) != seconds(native):
            return False
        local = self.delta(native, event["time"], before, "runtime", "native_start_receipt")
        diagnostic = self.diagnostics[-1]
        if not self.comparable(before, "runtime"):
            if not proof:
                return False
            diagnostic.update(warning="clock_disagreement", reason="native_history_with_unknown_calibration",
                              supporting_proof=proof, latency_seconds=None)
            if self.sources is not None and "receipt_delay_seconds" in self.sources:
                diagnostic["declared_latency_seconds"] = self.sources["receipt_delay_seconds"]
            return True
        if local < 0:
            return False
        if self.sources is not None and "receipt_delay_seconds" in self.sources:
            delay = seconds(self.sources["receipt_delay_seconds"])
            residual = local - delay
            if delay < 0 or (residual != 0 if self.native_precision == 0 else not 0 <= residual < self.native_precision):
                return False
            diagnostic.update(latency_seconds=float(delay), latency_basis="capture_receipt_delay",
                              quantization_residual_seconds=float(residual))
        elif self.native_precision:
            diagnostic.update(latency_seconds=None, latency_basis="quantized_native_timestamp",
                latency_lower_bound_seconds=float(max(0, local - self.native_precision)),
                latency_upper_bound_seconds=float(local))
        else:
            diagnostic.update(latency_seconds=float(local), latency_basis="precise_common_clock")
        if self.shift(before) != self.shift("runtime"):
            diagnostic.update(warning="clock_disagreement", reason="verified_clock_calibration",
                              supporting_proof=proof or "independent_native_history")
        # Notification latency is not native precision or a new timeout.
        return local >= 0
