"""Synthetic timing sources; reuse QA-owned controls, never DEV fixture helpers.

DEV-authored v8 receipt additions under the LLM-160-only founder exception:
see DEV-AMENDMENTS.md. These are declared synthetic inputs, never live proof.
"""

from copy import deepcopy
import importlib.util
from pathlib import Path


def load_qa(name, relative):
    path = Path(__file__).resolve().parents[1] / relative
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


command_data = load_qa("timing_qa142", "qa_llm142/fixtures.py")
handoff_data = load_qa("timing_qa143", "qa_llm143/qa143_data.py")


def command_sources(offset=0.0):
    record = command_data.evidence()
    inventory, history = command_data.pages()
    # Generate a different source clock, not a correction to an observed time.
    for event in record["events"]:
        if event["source"] in ("daemon", "runtime"):
            event["time"] += offset
    for page in history.values():
        for row in page["turns"]:
            row["started_at"] += offset
    record["timing_sources"] = {"clock_offset_seconds": offset,
        "clocks": {"service": "service-wall", "daemon": "mac-wall", "runtime": "mac-wall",
                   "history": "native-wall", "chatgpt": "founder-wall"},
        "claim_ack": {"event": "event-3", "command": "command-a", "assignment": "assignment-a",
                      "accepted": True, "sent_at": 102.9 + offset, "service_time": 103,
                      "received_at": 103.5 + offset, "clock": "mac-wall"}}
    return record, inventory, history


def observed_start(scope, assignment, native_at, received_at, reservation=None):
    """Exercise the real native-observation boundary without launching a runtime.

    A native frame and independent history describe the start. The adapter's
    clock describes receipt. No field or timestamp in the frame is rewritten.
    """
    from s0_handoff_runtime import HandoffRuntime
    actor = object.__new__(HandoffRuntime)
    actor.scope = deepcopy(scope)
    actor.clock = lambda: received_at
    emitted = []
    actor.emit = lambda value: emitted.append(deepcopy(value))
    actor.active = {"intent": {"assignment": assignment["assignment"],
                              "effort": assignment["requested_effort"], "resume": assignment["resumed"]},
                    "thread": assignment["thread"], "turn": assignment["turn"],
                    "started": False, "seen": {}, "queue": [], "terminal": None, "idle": False}
    if reservation is not None:
        actor.active["intent"]["reservation_receipt"] = deepcopy(reservation)
    frame = {"method": "turn/started", "params": {"threadId": assignment["thread"],
             "turn": {"id": assignment["turn"], "status": "inProgress", "createdAt": native_at}}}
    original = deepcopy(frame)
    actor.observe(frame)
    assert frame == original and len(emitted) == 1
    return emitted[0], original


def handoff_sources(contested=False, offset=0.0, receipt_delay=0.0):
    record = handoff_data.evidence(contested)
    inventory, history = handoff_data.pages()
    for event in record["events"]:
        if event["source"] == "runtime":
            event["time"] += offset
            if event["type"] == "request":
                event["payload"]["requested_at"] += offset
    frames = []
    for n, (assignment, native_at) in enumerate(zip(record["assignments"], (112, 122, 132)), 1):
        old = next(e for e in record["events"] if e["type"] == "started"
                   and e["assignment"] == assignment["assignment"])
        # Separate synthetic reserve response, captured before the outgoing
        # request. Its settled predecessor comes from the declared service source.
        reservation = {"intent": f"synthetic-intent-{n}", "assignment": f"synthetic-a{n}",
            "service_time": native_at - 1, "received_at": native_at - 1 + offset,
            "predecessor": None if n == 1 else {"assignment": f"synthetic-a{n-1}",
                "thread": "synthetic-q" if n == 2 else "synthetic-p",
                "turn": f"synthetic-turn-{n-1}", "terminal": "completed", "idle": True}}
        emitted, frame = observed_start(record["scope"], assignment, native_at,
                                       old["time"] + receipt_delay, reservation)
        record["events"][record["events"].index(old)] = emitted
        frames.append(frame)
    record["timing_sources"] = {"clock_offset_seconds": offset,
        "receipt_delay_seconds": receipt_delay, "native_precision_seconds": 1,
        "native_frames": frames, "clocks": {"service": "service-wall", "runtime": "mac-wall",
        "history": "native-wall"}}
    return record, inventory, history


def assess(sources, kind="handoff"):
    from s0_evidence import assess_trial
    from s0_handoff_evidence import assess_handoff
    record, inventory, history = deepcopy(sources)
    before = deepcopy((record, inventory, history))
    candidate = assess_trial if kind == "command" else assess_handoff
    result = candidate(record, lambda phase, cursor: deepcopy(inventory[phase, cursor]),
                       lambda phase, thread, cursor: deepcopy(history[phase, thread, cursor]))
    assert (record, inventory, history) == before, "assessment must preserve every raw source"
    return result
