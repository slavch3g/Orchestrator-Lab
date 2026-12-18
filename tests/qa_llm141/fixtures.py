"""Synthetic observations only. Never dispatch a turn or implement a candidate."""

from copy import deepcopy
from hashlib import sha256
import json

MODEL = "gpt-6.1-sol"
PAIRS = {"QA": [MODEL, "high"], "DEV": [MODEL, "medium"],
         "REV": [MODEL, "medium"], "PLAN": [MODEL, "medium"]}
OPERATIONS = ["initialize", "thread/start", "thread/resume", "turn/start",
              "turn/interrupt", "thread/read", "model/list", "account/read"]
SCHEMA = json.dumps({"synthetic": True, "operations": OPERATIONS}, sort_keys=True)
FACTS = {"version": "synthetic-1", "schema": SCHEMA,
         "schema_sha256": sha256(SCHEMA.encode()).hexdigest(),
         "operations": OPERATIONS, "account_mode": "chatgpt"}
CATALOG = {
    None: {"models": [{"id": "decoy", "efforts": ["low"]}], "next_cursor": "p2"},
    "p2": {"models": [{"id": MODEL, "efforts": ["medium", "high"]}],
           "next_cursor": None},
}
REQUEST = {"role": "QA", "model": MODEL, "effort": "high",
           "thread": "trial-q", "assignment": "a1"}
SAFE = "SAFE-CONTROL-141"
CANARY = "sk-synthetic-141-NOT-A-CREDENTIAL-0123456789"


def event(n, kind, turn, assignment, **payload):
    return {"id": f"event-{n}", "occurred_at": f"2026-01-01T00:00:{n:02d}Z",
            "source": "runtime", "severity": "Info", "type": kind,
            "category": "Session" if kind in ("idle", "closed", "released") else "Execution",
            "issue": "LLM-141", "dt": "synthetic-dt", "attempt": "synthetic-attempt",
            "session": "synthetic-qa", "workflow": "s0.1", "role": "QA",
            "thread": "trial-q", "turn": turn, "assignment": assignment,
            "payload": payload}


def record():
    """Independent expected transcript. These names are QA's normalized interface."""
    events = [
        event(1, "started", "t1", "a1", model=MODEL, effort="high", settings_source="runtime"),
        event(2, "terminal", "t1", "a1", state="completed"),
        event(3, "idle", "t1", "a1", active_turn=None),
        event(4, "started", "t2", "a2", model=MODEL, effort="high", settings_source="runtime"),
        event(5, "wait_request", "t2", "a2", marker=SAFE, identifier="Cobalt spool", read_only=True),
        event(6, "interrupt_request", "t2", "a2", active=True),
        event(7, "terminal", "t2", "a2", state="interrupted"),
        event(8, "action_settled", "t2", "a2", active=False),
        event(9, "idle", "t2", "a2", active_turn=None),
        event(10, "closed", "t2", "a2", ownership_ended=True),
        event(11, "released", "t2", "a2", history_retained=True),
    ]
    return {"trial_threads": ["trial-q"], "events": events,
            "dispatch": [{"thread": "trial-q", "turn": "t1", "assignment": "a1",
                          "model": MODEL, "effort": "high"},
                         {"thread": "trial-q", "turn": "t2", "assignment": "a2",
                          "model": MODEL, "effort": "high"}],
            "inputs": [{"assignment": "a1", "thread": "trial-q", "automatic": True,
                        "marker": SAFE, "instruction": "count items", "references": ["issue", "role", "fixture"]},
                       {"assignment": "a2", "thread": "trial-q", "automatic": True,
                        "instruction": "read second identifier"}],
            "reads": [{"reference": r, "source": "tool", "read_only": True,
                       "thread": "trial-q", "turn": "t1", "assignment": "a1"}
                      for r in ("issue", "role", "fixture")],
            "output": {"count": 2, "thread": "trial-q", "turn": "t1", "assignment": "a1"},
            "fixture": {"blob": "b99da8c523aecabdee6d5f050d5c31c98286cea0",
                        "count": 2, "second_identifier": "Cobalt spool"},
            "safe_marker": SAFE, "usage": None, "interventions": [], "reroutes": []}


def history_pages():
    first = {"thread": "trial-q", "turn": "t1", "assignment": "a1", "started": True,
             "terminal": "completed", "model": MODEL, "effort": "high"}
    second = {**first, "turn": "t2", "assignment": "a2", "terminal": "interrupted"}
    return {("before", None): {"turns": [], "next_cursor": None},
            ("after", None): {"turns": [first], "next_cursor": "last"},
            ("after", "last"): {"turns": [second], "next_cursor": None}}


def clone(value):
    return deepcopy(value)
