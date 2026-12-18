"""Synthetic DEV inputs, isolated from the independently authored suite."""
from copy import deepcopy
import os
from urllib.parse import urlsplit
from uuid import uuid4

from s0_control import open_trial

SCOPE = {"issue": "LLM-142", "repo": "synthetic/repository", "target": "s0-validation",
         "permission_digest": "synthetic-permissions", "consent": "synthetic-consent", "daemon": "daemon-a",
         "issuer": "https://identity.invalid", "audience": "synthetic-control", "founder": "founder-a"}
PAYLOAD = {k: SCOPE[k] for k in ("issue", "repo", "target", "permission_digest", "consent", "daemon")}
PAYLOAD.update(role="QA", model="gpt-6.1-sol", effort="high", fixture="readonly-inventory", challenge="synthetic-challenge")
CLAIMS = {"iss": SCOPE["issuer"], "aud": SCOPE["audience"], "sub": SCOPE["founder"], "role": "founder",
          "scopes": ["start_dt", "get_status"], "consent": SCOPE["consent"], "revoked": False, "exp": 1000}


class Harness:
    def __init__(self):
        self.dsn = os.environ.get("S0_QA_DATABASE_URL", "")
        parsed = urlsplit(self.dsn)
        if (os.environ.get("S0_QA_DISPOSABLE") != "1" or parsed.hostname not in ("127.0.0.1", "localhost", "postgres")
                or parsed.path != "/s0_qa" or parsed.scheme not in ("postgresql", "postgres")):
            raise ValueError("explicit disposable PostgreSQL required")
        self.now, self.starts = 100.0, []
        self.namespace = "dev_" + uuid4().hex
        self.claims = deepcopy(CLAIMS)
        self.trial = self.open()

    def verify(self, token):
        if token != "founder-token":
            raise ValueError("invalid synthetic signature")
        return deepcopy(self.claims)

    def dispatch(self, command):
        self.starts.append(deepcopy(command))
        return {"thread": "synthetic-thread", "turn": "synthetic-turn", "state": "completed",
                "challenge": command["challenge"], "output": command["challenge"] + ": 2",
                "model": None, "effort": None, "usage": None, "duration": None}

    def open(self, **overrides):
        args = dict(database_url=self.dsn, namespace=self.namespace, clock=lambda: self.now,
                    dispatch=self.dispatch, verify_oauth=self.verify, daemon_token="daemon-token", scope=deepcopy(SCOPE))
        args.update(overrides)
        return open_trial(**args)

    def call(self, path, body=None, token="daemon-token", trial=None, method="POST"):
        return (trial or self.trial).request(method, path, json=body, bearer=token)

    def start(self, key="synthetic-key", trial=None):
        return self.call("/mcp/start_dt", {"key": key, "payload": deepcopy(PAYLOAD)}, "founder-token", trial)

    def created(self):
        assert self.call("/v1/daemons/heartbeat", {"daemon": SCOPE["daemon"]})["status"] == 200
        response = self.start()
        assert response["status"] == 200
        return response["body"]["command"]

    def status(self, command):
        return self.call("/mcp/get_status", {"command": command}, "founder-token")["body"]

    def close(self):
        self.trial.close(drop=True)
