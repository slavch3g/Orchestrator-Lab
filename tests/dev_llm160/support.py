"""DEV synthetic captures; no live runtime, calibration or acceptance claim."""

from copy import deepcopy
import importlib.util
from pathlib import Path


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parents[1] / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


command_data = load("dev160_command_inputs", "qa_llm142/fixtures.py")
handoff_data = load("dev160_handoff_inputs", "qa_llm143/qa143_data.py")
command_dev = load("dev160_command_harness", "dev_llm142/support.py")
handoff_dev = load("dev160_handoff_harness", "dev_llm143/support.py")


def command(offset=0):
    r, inventory, history = command_data.evidence(), *command_data.pages()
    for event in r["events"]:
        if event["source"] in ("runtime", "daemon"):
            event["time"] += offset
    for page in history.values():
        for row in page["turns"]:
            row["started_at"] += offset
    r["timing_sources"] = {"clock_offset_seconds": offset,
        "clocks": {"service": "server", "daemon": "worker", "runtime": "worker"},
        "claim_ack": {"event": "event-3", "command": "command-a", "assignment": "assignment-a",
                      "accepted": True, "clock": "worker", "received_at": 103.5 + offset}}
    return r, inventory, history


def handoff(contested=False, offset=0, delay=0):
    r, inventory, history = handoff_data.evidence(contested), *handoff_data.pages()
    for event in r["events"]:
        if event["source"] == "runtime":
            event["time"] += offset
            if event["type"] == "request":
                event["payload"]["requested_at"] += offset
    for n, native in enumerate((112, 122, 132), 1):
        event = next(e for e in r["events"] if e["type"] == "started" and e["assignment"] == f"synthetic-a{n}")
        event["payload"]["native_started_at"] = native
        event["time"] += delay
    r["timing_sources"] = {"clock_offset_seconds": offset, "receipt_delay_seconds": delay,
        "clocks": {"service": "server", "runtime": "observer", "history": "native"}}
    return r, inventory, history


def assess(source, kind="handoff"):
    from s0_evidence import assess_trial
    from s0_handoff_evidence import assess_handoff
    r, inv, hist = deepcopy(source)
    before = deepcopy((r, inv, hist))
    result = (assess_trial if kind == "command" else assess_handoff)(r,
        lambda phase, cursor: deepcopy(inv[phase, cursor]),
        lambda phase, thread, cursor: deepcopy(hist[phase, thread, cursor]))
    assert (r, inv, hist) == before
    return result


def reserved_handoff(offset):
    """Explicit independent synthetic reserve responses, not summary-derived proof."""
    source = handoff(True, offset)
    record = source[0]
    del record["timing_sources"]
    for n, (service_time, thread, turn) in enumerate(
            ((111, "synthetic-q", "synthetic-turn-1"),
             (121, "synthetic-p", "synthetic-turn-2"),
             (131, "synthetic-q", "synthetic-turn-3")), 1):
        predecessor = None if n == 1 else {
            "assignment": f"synthetic-a{n-1}", "thread": "synthetic-q" if n == 2 else "synthetic-p",
            "turn": f"synthetic-turn-{n-1}", "terminal": "completed", "idle": True}
        captured = {"intent": f"synthetic-intent-{n}", "assignment": f"synthetic-a{n}",
                    "service_time": service_time, "received_at": service_time + offset,
                    "predecessor": predecessor}
        event = next(e for e in record["events"] if e["type"] == "started"
                     and (e["thread"], e["turn"]) == (thread, turn))
        event["payload"]["reservation_receipt"] = captured
    return source
