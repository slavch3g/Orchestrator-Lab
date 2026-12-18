"""Synthetic inputs only. These observations are controls, never live proof."""

from copy import deepcopy

MODEL = "gpt-6.1-sol"
CANARY = "synthetic-secret-canary"
SCOPE = {"issue": "LLM-142", "repo": "synthetic/repository",
         "target": "s0-validation", "permission_digest": "synthetic-permissions",
         "consent": "synthetic-consent", "daemon": "daemon-a",
         "issuer": "https://identity.invalid", "audience": "synthetic-control",
         "founder": "founder-a"}
PAYLOAD = {k: SCOPE[k] for k in ("issue", "repo", "target", "permission_digest", "consent", "daemon")}
PAYLOAD.update({"role": "QA", "model": MODEL, "effort": "high",
                "challenge": "synthetic-challenge", "fixture": "readonly-inventory"})
TOKENS = {
    "founder-token": {"sub": "founder-a", "role": "founder", "iss": SCOPE["issuer"],
                      "aud": SCOPE["audience"], "scopes": ["start_dt", "get_status"],
                      "exp": 1000, "consent": SCOPE["consent"], "revoked": False},
    "agent-token": {"sub": "agent-a", "role": "QA", "iss": SCOPE["issuer"],
                    "aud": SCOPE["audience"], "scopes": ["start_dt", "get_status"],
                    "exp": 1000, "consent": SCOPE["consent"], "revoked": False},
}


def clone(value):
    return deepcopy(value)


class Clock:
    def __init__(self):
        self.value = 100.0

    def __call__(self):
        return self.value

    def advance(self, seconds):
        self.value += seconds


def evidence():
    correlation = {"issue": "LLM-142", "attempt": "attempt-a", "command": "command-a",
                   "assignment": "assignment-a", "session": "session-a", "daemon": "daemon-a",
                   "thread": "new-thread", "turn": "turn-a"}
    events = []
    for n, (kind, source, category) in enumerate([
        ("authorized", "service", "authorization"),
        ("pending", "service", "execution"),
        ("claimed", "service", "execution"),
        ("dispatch", "daemon", "execution"),
        ("started", "runtime", "execution"),
        ("terminal", "runtime", "execution"),
        ("idle", "runtime", "session"),
        ("persisted", "service", "execution"),
    ], 1):
        events.append({"id": "event-" + str(n), "time": 100 + n, "source": source,
                       "category": category, "severity": "Info", "type": kind,
                       **correlation, "payload": {}})
    events[3]["payload"] = {"model": MODEL, "effort": "high", "role": "QA"}
    events[4]["payload"] = {"model": None, "effort": None}
    events[5]["payload"] = {"state": "completed", "challenge": "synthetic-challenge",
                            "output": "synthetic-challenge: 2", "error": None,
                            "usage": {"input_tokens": 9, "output_tokens": 4}, "duration": 2.0}
    return {"mode": "synthetic", "workflow": "s0.2", "configuration": "synthetic-config",
            "authorization": "synthetic-authority", "revision": "synthetic-revision",
            "correlation": correlation, "request_key": "key-a", "challenge": "synthetic-challenge",
            "events": events, "measured_start": 99, "measured_end": 110,
            "interventions": [], "capture_errors": [], "history_errors": [],
            "chatgpt": {"source": "ChatGPT", "oauth": True, "request_key": "key-a",
                        "command": "command-a", "attempt": "attempt-a", "start_time": 100,
                        "status_time": 109},
            "status": {"state": "Succeeded", "persisted": True, "fresh": True,
                       "observed_at": 109, "updated_at": 108, **correlation,
                       "result": "synthetic-challenge: 2"},
            "negative_starts": {"replay": 0, "conflict": 0, "invalid": 0, "expired": 0},
            "settings": {"requested_model": MODEL, "requested_effort": "high",
                         "catalog_supported": True, "runtime_model": None,
                         "runtime_effort": None, "reroutes": []},
            "usage": {"input_tokens": 9, "output_tokens": 4}, "duration": 2.0}


def pages():
    """The new thread is absent from a complete inventory, not assumed empty."""
    old = {"thread": "old-thread", "turn": "old-turn", "started": True,
           "terminal": "completed", "started_at": 50, "model": None, "effort": None}
    new = {"thread": "new-thread", "turn": "turn-a", "started": True,
           "terminal": "completed", "started_at": 105, "model": None, "effort": None}
    inventory = {("before", None): {"threads": ["old-thread"], "next_cursor": "last"},
                 ("before", "last"): {"threads": [], "next_cursor": None},
                 ("after", None): {"threads": ["old-thread"], "next_cursor": "new"},
                 ("after", "new"): {"threads": ["new-thread"], "next_cursor": None}}
    history = {("before", "old-thread", None): {"turns": [old], "next_cursor": "last"},
               ("before", "old-thread", "last"): {"turns": [], "next_cursor": None},
               ("after", "old-thread", None): {"turns": [clone(old)], "next_cursor": None},
               ("after", "new-thread", None): {"turns": [new], "next_cursor": "last"},
               ("after", "new-thread", "last"): {"turns": [], "next_cursor": None}}
    return inventory, history
