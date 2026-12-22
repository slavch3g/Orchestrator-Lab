"""DEV synthetic captures; no live runtime, calibration or acceptance claim."""

from copy import deepcopy
from decimal import Decimal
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
                      "accepted": True, "clock": "worker", "received_at": 103.5 + offset,
                      "sent_at": 102.9 + offset, "service_time": 103}}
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
        event["payload"]["reservation_receipt"] = {
            "intent": f"synthetic-intent-{n}", "assignment": f"synthetic-a{n}",
            "service_time": native - 1, "received_at": native - 1 + offset,
            "predecessor": None if n == 1 else {"assignment": f"synthetic-a{n-1}",
                "thread": "synthetic-q" if n == 2 else "synthetic-p",
                "turn": f"synthetic-turn-{n-1}", "terminal": "completed", "idle": True}}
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


def shared_host_handoff(contested=False, offset=0, delay=0):
    """Independent synthetic host clock, native frames and service replies.

    The real observation method receives a frame and a host receipt clock.
    Native history is generated separately on that same declared host clock.
    No real turn, transport, fixture or clock calibration is performed.
    """
    from s0_handoff_runtime import HandoffRuntime

    def host(value):
        return float(Decimal(str(value)) + Decimal(str(offset)))

    r, inventory, history = handoff_data.evidence(contested), *handoff_data.pages()
    for event in r["events"]:
        if event["source"] == "runtime":
            event["time"] = host(event["time"])
            if event["type"] == "request":
                event["payload"]["requested_at"] = host(event["payload"]["requested_at"])
    frames = []
    for n, (native_time, reserved_at, thread, role) in enumerate(
            ((112, 111, "synthetic-q", "QA"), (122, 121, "synthetic-p", "PLAN"),
             (132, 131, "synthetic-q", "QA")), 1):
        predecessor = None if n == 1 else {
            "assignment": f"synthetic-a{n-1}", "thread": "synthetic-q" if n == 2 else "synthetic-p",
            "turn": f"synthetic-turn-{n-1}", "terminal": "completed", "idle": True}
        intent = {"assignment": f"synthetic-a{n}", "resume": n == 3,
            "effort": "medium" if role == "PLAN" else "high", "reservation_receipt": {
                "intent": f"synthetic-intent-{n}", "assignment": f"synthetic-a{n}",
                "service_time": reserved_at, "received_at": host(reserved_at), "predecessor": predecessor}}
        native = host(native_time)
        received = float(Decimal(str(native)) + Decimal(str(delay)))
        actor = object.__new__(HandoffRuntime)
        actor.scope, actor.clock = deepcopy(r["scope"]), lambda: received
        emitted = []
        actor.emit = lambda event: emitted.append(deepcopy(event))
        actor.active = {"intent": intent, "thread": thread, "turn": f"synthetic-turn-{n}",
                        "started": False, "seen": {}, "queue": [], "terminal": None, "idle": False}
        frame = {"method": "turn/started", "params": {"threadId": thread,
            "turn": {"id": f"synthetic-turn-{n}", "status": "inProgress", "createdAt": native}}}
        frames.append(deepcopy(frame))
        actor.observe(frame)
        assert frame == frames[-1] and len(emitted) == 1
        old = next(e for e in r["events"] if e["type"] == "started" and e["assignment"] == intent["assignment"])
        r["events"][r["events"].index(old)] = emitted[0]
    for (phase, thread, cursor), page in history.items():
        if phase == "after" and thread in ("synthetic-q", "synthetic-p"):
            for row in page["turns"]:
                row["started_at"] = host(row["started_at"])
    r["timing_sources"] = {"clock_offset_seconds": offset, "receipt_delay_seconds": delay,
        "clocks": {"service": "server", "runtime": "shared-host", "history": "shared-host"},
        "native_frames": frames}
    return r, inventory, history
