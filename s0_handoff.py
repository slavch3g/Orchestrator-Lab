"""DEV-owned synthetic-input adapter for the production S0 handoff boundaries.

Only founder authentication, fixture reads and native launches are test inputs.
Authorization, persistence, transaction and daemon routing paths are production.
Production wiring is explicit in s0_handoff_runtime; importing starts nothing.
"""

from hashlib import sha256
import hmac
import re

from s0_handoff_daemon import HandoffRouter
from s0_handoff_service import HandoffService, require
from s0_handoff_evidence import assess_handoff


class Trial:
    def __init__(self, service, dispatch):
        self.service = service
        self.router = HandoffRouter(service.request, service.daemon_token, dispatch)

    def start(self, key, bearer):
        return self.service.request("POST", "/mcp/start_dt", json={"key": key}, bearer=bearer)["body"]

    def scoped_credential(self, assignment):
        return self.service.trusted_credential(assignment)

    def revoke_credential(self, assignment):
        self.service.revoke_credential(assignment)

    def register(self, comment_id, sha256, bearer):
        return self.service.request("POST", "/v1/handoffs/register",
                                    json={"comment": comment_id, "digest": sha256}, bearer=bearer)["body"]

    def claim(self, comment_id, bearer, before_claim=None):
        return self.service.request("POST", "/v1/handoffs/claim", json={"comment": comment_id},
                                    bearer=bearer, before_claim=before_claim)["body"]

    def dispatch_ready(self, bearer):
        # Authenticate the adapter input too; a failed test call cannot invoke
        # the router with its separately held trusted credential.
        if not isinstance(bearer, str) or not hmac.compare_digest(bearer, self.service.daemon_token):
            return self.service.deny("rejected", "daemon required")
        return self.router.dispatch_ready()

    def settle(self, assignment, terminal, idle, bearer):
        state = self.snapshot()
        row = next((x for x in state["assignments"] if x["assignment"] == assignment), {})
        return self.service.request("POST", "/v1/handoffs/settle", bearer=bearer,
                                    json={"assignment": assignment, "thread": row.get("thread"),
                                          "turn": row.get("turn"), "terminal": terminal, "idle": idle})["body"]

    def snapshot(self):
        return self.service.snapshot()

    def close(self, drop=False):
        self.service.close(drop)


def open_trial(*, database_url, namespace, scope, clock, dispatch, read_comment,
               founder_token, daemon_token):
    require(namespace.startswith(("qa143_", "dev143_")), "isolated test namespace required")

    def founder_auth(token, operation):
        require(isinstance(token, str) and hmac.compare_digest(token, founder_token), "founder required")

    def fixture_input(payload, state):
        # Synthetic authorized fixture-read seam, not a production attestation.
        # The real verifier independently reads the bounded delta/reassessment.
        require(re.fullmatch(r"[0-9a-f]{64}", payload["revision"]), "fixture digest required")

    key = hmac.new(daemon_token.encode(), ("isolated-helper:" + founder_token).encode(), sha256).digest()
    return Trial(HandoffService(database_url=database_url, namespace=namespace, scope=scope, clock=clock,
                  read_comment=read_comment, verify_fixture=fixture_input, credential_key=key,
                  daemon_token=daemon_token, founder_auth=founder_auth), dispatch)
