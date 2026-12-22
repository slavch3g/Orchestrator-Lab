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


def evidence(contested=False):
    """Copy the complete independent source once for isolated DEV challenges."""
    return deepcopy(qa_evidence(contested))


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
