"""Synthetic DEV inputs; never a source of live trial observations."""

from copy import deepcopy
import os
from pathlib import Path
import sys
from urllib.parse import urlsplit
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qa_llm143"))
from qa143_data import SCOPE, Clock, comment, digest, evidence as qa_evidence, pages  # noqa: E402

from s0_handoff import open_trial


def execution_source(contested=False):
    """Explicit synthetic wire input, independent of the handoff summaries.

    Production captures these fields from its real RPC parameters/response.
    This fixture is not a claim that a native runtime or live read happened.
    """
    from s0_handoff_runtime import GOVERNANCE, REQUEST_REFERENCE, request_evidence
    from s0_handoff_service import canonical
    attempt = "synthetic-contested" if contested else "synthetic-clean"
    sent = comment(assignment="synthetic-a2", role="PLAN", recipient="QA", outcome="revalidated",
                   session="synthetic-p", revision="b" * 64, identifier="synthetic-comment-b", attempt=attempt)
    reference = {"intent": "synthetic-intent-3", "winner": "synthetic-comment-b", "digest": digest(sent["body"])}
    instruction = (GOVERNANCE + " Read https://linear.app/synthetic/issue/SYNTHETIC-FIXTURE#comment-synthetic-comment-b"
                   + " and execute only the authorized assignment." + REQUEST_REFERENCE + canonical(reference))
    parameters = {"threadId": "synthetic-q", "model": "gpt-6.1-sol", "effort": "high",
                  "input": [{"type": "text", "text": instruction}]}
    proof = {**request_evidence(parameters), "requested_at": 131.25}
    event = {"id": "synthetic-wire-request-3", "source": "runtime", "type": "request", "severity": "Info",
             "time": 132.25, "issue": "SYNTHETIC-143", "attempt": attempt, "workflow": "s0.2",
             "assignment": "synthetic-a3", "thread": "synthetic-q", "turn": "synthetic-turn-3", "payload": proof}
    return event, parameters


def evidence(contested=False):
    """DEV positive fixture supplies the new execution source; QA1 stays intact."""
    record = qa_evidence(contested)
    event, _ = execution_source(contested)
    record["events"].append(event)
    # Explicit synthetic persisted-state input, including the production field
    # omitted by the old QA fixture. No assessor fills missing evidence itself.
    record["handoffs"][1]["intent"]["digest"] = event["payload"]["digest"]
    if contested:
        record["race"]["durable_intents"][0]["digest"] = event["payload"]["digest"]
    return record


class Harness:
    def __init__(self):
        self.dsn = os.environ.get("S0_QA_DATABASE_URL", "")
        parsed = urlsplit(self.dsn)
        assert os.environ.get("S0_QA_DISPOSABLE") == "1"
        assert parsed.scheme in ("postgres", "postgresql") and parsed.hostname in ("localhost", "127.0.0.1", "postgres")
        assert parsed.path == "/s0_qa"
        self.namespace = "dev143_" + uuid4().hex
        self.clock, self.comments, self.launches = Clock(), {}, []
        self.dispatch = self.default_dispatch
        self.client = self.open()

    def default_dispatch(self, intent):
        self.launches.append(deepcopy(intent))
        return {"thread": intent["thread"] or "synthetic-thread-" + intent["role"],
                "turn": "synthetic-turn-" + str(len(self.launches)), "state": "started"}

    def open(self):
        return open_trial(database_url=self.dsn, namespace=self.namespace, scope=deepcopy(SCOPE),
            clock=self.clock, dispatch=lambda i: self.dispatch(i), read_comment=lambda i: deepcopy(self.comments[i]),
            founder_token="synthetic-founder-secret", daemon_token="synthetic-daemon-secret")

    def begin(self):
        assert self.client.start("synthetic-request", "synthetic-founder-secret")["accepted"]
        self.client.dispatch_ready("synthetic-daemon-secret")
        return self.client.snapshot()["active"]

    def put(self, active, identifier="synthetic-comment", **changes):
        c = comment(assignment=active["assignment"], session=active["session"], role=active["role"],
            recipient="QA" if active["role"] == "PLAN" else "PLAN",
            outcome="revalidated" if active["role"] == "PLAN" else "CHANGES_REQUESTED",
            revision="b" * 64 if active["role"] == "PLAN" else "a" * 64, identifier=identifier, **changes)
        self.comments[identifier] = c
        return c

    def registered(self):
        active = self.begin()
        c = self.put(active)
        token = self.client.scoped_credential(active["assignment"])
        assert self.client.register(c["id"], digest(c["body"]), token)["registered"]
        return active, c, token

    def close(self):
        self.client.close(drop=True)


def receipted_evidence():
    r = evidence(True)
    for submission in r["race"]["submissions"]:
        if submission["accepted"]:
            submission["receipt"] = deepcopy(r["handoffs"][1]["receipt"])
        else:
            submission["receipt"] = {"id": "synthetic-receipt-loser", "persisted": True,
                "assignment": submission["assignment"], "comment": submission["comment"]["id"],
                "digest": submission["digest"]}
    return r


def assess(record):
    from s0_handoff import assess_handoff
    inventory, history = pages()
    return assess_handoff(record, lambda phase, cursor: deepcopy(inventory[(phase, cursor)]),
                          lambda phase, thread, cursor: deepcopy(history[(phase, thread, cursor)]))
