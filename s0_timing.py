"""Private clock-source reconciliation; never changes an observed timestamp.

Optional capture calibration is evidence, not an instruction to extend a local
deadline. Callers must also reconcile identities and actual causal receipts.
"""

from decimal import Decimal
import math


MAX_SKEW_SECONDS = 10


def seconds(value):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("finite timestamp required")
    return Decimal(str(value))


class ClockChecks:
    def __init__(self, record, diagnostics):
        self.diagnostics = diagnostics
        self.sources = record.get("timing_sources")
        self.offset = Decimal(0)
        self.unmeasured_causal = False
        if self.sources is not None:
            if not isinstance(self.sources, dict):
                raise ValueError("clock sources required")
            self.offset = seconds(self.sources["clock_offset_seconds"])
            self.diagnostics.append({"comparison": "capture_clock_calibration",
                "signed_delta_seconds": float(self.offset), "allowance_seconds": MAX_SKEW_SECONDS})
            if abs(self.offset) > MAX_SKEW_SECONDS:
                raise ValueError("unreconciled clock discrepancy")
            clocks = self.sources["clocks"]
            if (not isinstance(clocks, dict) or not {"service", "runtime"} <= set(clocks)
                    or not all(isinstance(v, str) and v for v in clocks.values())):
                raise ValueError("clock provenance required")
            if self.offset and any(clocks.get(k) == clocks.get("service") for k in ("runtime", "daemon")
                                   if k in clocks):
                raise ValueError("conflicting clock calibration")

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
            "after_clock": after, "signed_delta_seconds": float(raw),
            "clock_delta_seconds": float(calibration), "causal_delta_seconds": float(reconciled)})
        return reconciled

    def ordered(self, first, second, before, after, comparison):
        delta = self.delta(first, second, before, after, comparison)
        allowance = MAX_SKEW_SECONDS if (self.sources is None and self.unmeasured_causal
                                         and self.domain(before) != self.domain(after)) else 0
        return delta >= -allowance

    def native_start(self, history, event, *, native_local=False):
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
        if self.sources is None and not native_local:
            return abs(local) <= MAX_SKEW_SECONDS
        if self.sources is not None and "receipt_delay_seconds" in self.sources:
            delay = seconds(self.sources["receipt_delay_seconds"])
            if delay < 0 or local != delay:
                return False
        # Native whole-second precision is distinct from observed delivery
        # latency. Local lifecycle ordering and request causality stay strict.
        return 0 <= local < 1
