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

    def delta(self, first, second, before, after, comparison):
        raw = seconds(second) - seconds(first)
        calibration = self.shift(after) - self.shift(before)
        reconciled = raw - calibration
        self.diagnostics.append({"comparison": comparison, "before_clock": before,
            "after_clock": after, "raw_before": first, "raw_after": second,
            "before_precision_seconds": 1 if before == "native" else None,
            "after_precision_seconds": 1 if after == "native" else None,
            "signed_delta_seconds": float(raw),
            "calibration_known": self.comparable(before, after),
            "clock_delta_seconds": float(calibration) if self.comparable(before, after) else None,
            "causal_delta_seconds": float(reconciled) if self.comparable(before, after) else None})
        return reconciled

    def comparable(self, before, after):
        return self.calibrated or self.domain(before) == self.domain(after)

    def ordered(self, first, second, before, after, comparison, *, proof=None):
        delta = self.delta(first, second, before, after, comparison)
        diagnostic = self.diagnostics[-1]
        if self.comparable(before, after):
            if delta < 0:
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
        if native is None:
            # Legacy evidence has no separate native notification timestamp.
            # Retain its precision rule; calibration cannot invent that source.
            if self.sources is not None and not native_local:
                return False
            delta = abs(self.delta(history, event["time"], "runtime" if native_local else "native",
                                   "runtime", "legacy_native_receipt"))
            return delta < 1 if native_local else delta == 0
        if seconds(history) != seconds(native):
            return False
        local = self.delta(native, event["time"], "runtime" if native_local else "native",
                           "runtime", "native_start_receipt")
        before = "runtime" if native_local else "native"
        diagnostic = self.diagnostics[-1]
        if not self.comparable(before, "runtime"):
            if not proof:
                return False
            diagnostic.update(warning="clock_disagreement", reason="native_history_with_unknown_calibration",
                              supporting_proof=proof, latency_seconds=None)
            if self.sources is not None and "receipt_delay_seconds" in self.sources:
                diagnostic["declared_latency_seconds"] = self.sources["receipt_delay_seconds"]
            return True
        if self.sources is not None and "receipt_delay_seconds" in self.sources:
            delay = seconds(self.sources["receipt_delay_seconds"])
            if delay < 0 or local != delay:
                return False
        diagnostic["latency_seconds"] = float(local)
        if self.shift(before) != self.shift("runtime"):
            diagnostic.update(warning="clock_disagreement", reason="verified_clock_calibration",
                              supporting_proof=proof or "independent_native_history")
        # Notification latency is not native precision or a new timeout.
        return local >= 0
