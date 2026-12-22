"""Synthetic transport inputs through the real OAuth, DB, helper and driver paths."""

from copy import deepcopy
from threading import Barrier
import tempfile
import unittest

from support import Harness, SCOPE
from test_runtime import RPC, FixtureDouble
from s0_contract import CORE_OPERATIONS
from s0_control import CommandService
from s0_handoff_daemon import HandoffRouter
from s0_handoff_driver import HandoffDriver
from s0_handoff_runtime import FixtureVerifier, HandoffRuntime, ScopedHelper, build_handoff_service
from s0_handoff_service import BINDINGS, canonical, digest


class ScenarioRPC(RPC):
    def __init__(self, verifier, contested):
        super().__init__(early=True, idle_first=True)
        self.verifier, self.contested = verifier, contested

    def call(self, method, params):
        response = super().call(method, params)
        if method == "turn/start":
            turn, index = response["turn"]["id"], self.number - 1
            terminal_frames = self.frames[-2:]
            self.frames = []
            calls = [("read_reference", {"reference": ref}) for ref in ("issue", "role", "governance")]
            if index:
                calls.append(("read_handoff", {}))
            calls += [("activate", {}), ("read_fixture", {})]
            if index == 1:
                calls.append(("revise_rule", {"tie_break": self.verifier.corrected["tie_break"],
                                             "reassessment": self.verifier.reassessment}))
            count = 2 if self.contested and index == 1 else 1
            for n in range(count):
                calls.append(("handoff", {"evidence": [f"synthetic-independent-evidence-{index}-{n}"],
                    "rule_example": {"equal_totals": [7, 7], "expected_first": "alpha"} if index == 2 else None}))
            for n, (operation, arguments) in enumerate(calls):
                self.frames.append(self.frame("item/tool/call", {"turnId": turn, "tool": "fixture_tool",
                    "arguments": {"operation": operation, "arguments": arguments}}, 1000 * self.number + n))
            self.frames.extend(terminal_frames)
        return response


class NeverStop:
    def is_set(self):
        return False
    def wait(self, seconds):
        return False


class IntegrationChecks(unittest.TestCase):
    def setUp(self):
        self.h = Harness()
        self.addCleanup(self.h.close)
        self.control_scope = {**{k: SCOPE[k] for k in ("issue", "repo", "target")},
            "permission_digest": "synthetic-permissions", "consent": "synthetic-consent", "daemon": "synthetic-daemon",
            "issuer": "https://auth.synthetic.test", "audience": "synthetic-audience", "founder": "synthetic-founder"}
        def verify(token):
            if token != "synthetic-oauth":
                raise ValueError()
            return {"iss": self.control_scope["issuer"], "aud": self.control_scope["audience"],
                "sub": self.control_scope["founder"], "role": "founder", "revoked": False,
                "consent": self.control_scope["consent"], "scopes": ["start_dt", "get_status"], "exp": 1000}
        # A separate namespace keeps the seam's already initialized state apart
        # from this production factory, which refuses persisted scope drift.
        self.namespace = self.h.namespace + "p"
        self.control = CommandService(self.h.dsn, self.namespace, self.h.clock, verify,
                                      "synthetic-daemon-secret", self.control_scope)
        self.addCleanup(lambda: self.control.close(drop=True))
        self.assertEqual(self.control.request("POST", "/v1/daemons/heartbeat",
            json={"daemon": "synthetic-daemon"}, bearer="synthetic-daemon-secret")["status"], 200)
        initial = {"tie_break": None, "items": ["alpha", "beta"]}
        corrected = {**initial, "tie_break": "lexical ascending"}
        self.linear = FixtureDouble(initial)
        self.verifier = FixtureVerifier(self.linear, initial=initial, corrected=corrected,
            time_minutes=8, xyz=[3, 2, 3], permissions=["synthetic-fixture-only"])
        self.scope = {**deepcopy(SCOPE), "revision": digest(canonical(initial)),
            "fixture_url": "https://linear.app/synthetic/issue/SYNTHETIC-FIXTURE"}

    def build(self, observer=None):
        return build_handoff_service(self.control, scope=self.scope, linear=self.linear,
            verify_fixture=self.verifier, credential_key=b"synthetic-helper-key-material-32-bytes", preclaim_observer=observer)

    def start(self, gateway, bearer="synthetic-oauth"):
        return gateway.request("POST", "/mcp/start_dt", json={"key": "synthetic-key", "payload":
            {k: self.scope[k] for k in (*BINDINGS, "repo", "target", "revision")}}, bearer=bearer)

    def test_oauth_founder_and_live_health_are_mandatory(self):
        gateway = self.build()
        self.assertGreaterEqual(self.start(gateway, "synthetic-daemon-secret")["status"], 300)
        self.assertFalse(gateway.handoff.snapshot()["held"])
        self.h.clock.value += 45
        self.assertGreaterEqual(self.start(gateway)["status"], 300)
        self.assertEqual(gateway.handoff.snapshot()["version"], 0)

    def test_revoked_consent_prevents_even_an_oauth_authenticated_start(self):
        gateway = self.build()
        self.control.revoke_consent("synthetic-consent")
        self.assertGreaterEqual(self.start(gateway)["status"], 300)
        self.assertEqual(gateway.handoff.snapshot()["version"], 0)

    def test_status_is_scoped_and_never_grants_start_authority(self):
        gateway = self.build()
        self.assertEqual(self.start(gateway)["status"], 200)
        for token in (None, "synthetic-daemon-secret", "synthetic-foreign"):
            self.assertGreaterEqual(gateway.request("POST", "/mcp/get_status",
                json={"command": self.scope["attempt"]}, bearer=token)["status"], 300)
        self.assertEqual(gateway.request("POST", "/mcp/get_status",
            json={"command": self.scope["attempt"]}, bearer="synthetic-oauth")["status"], 200)

    def exercise(self, contested):
        barrier = Barrier(2, timeout=10)
        validated = []
        def overlap(state):
            if contested and state["version"] == 2:
                validated.append(state)
                barrier.wait()
        gateway = self.build(overlap)
        rpc, events = ScenarioRPC(self.verifier, contested), []
        if contested:
            rpc.authority["scenario"] = "contested"
        facts = {"version": "synthetic-version", "schema": "{}", "schema_sha256": digest("{}"),
            "operations": list(CORE_OPERATIONS), "account_mode": "chatgpt", "ordinary_usage_allowed": True}
        with tempfile.TemporaryDirectory() as cwd:
            def helpers(intent):
                return ScopedHelper(intent=intent, scope=self.scope, linear=self.linear,
                    request=gateway.request, credential=gateway.handoff.trusted_credential,
                    references={key: lambda: "synthetic assigned source" for key in ("issue", "role", "governance")},
                    verifier=self.verifier, competing_returns=contested and intent["role"] == "PLAN")
            def emit(event):
                events.append(deepcopy(event))
                response = gateway.request("POST", "/v1/handoffs/events", json={"events": [event]},
                                            bearer="synthetic-daemon-secret")
                self.assertEqual(response["status"], 200)
            runtime = HandoffRuntime(rpc, facts, authority=rpc.authority, scope=self.scope,
                private_cwd=cwd, helper_factory=helpers, emit=emit, clock=self.h.clock)
            router = HandoffRouter(gateway.request, "synthetic-daemon-secret", runtime)
            competitors = tuple(HandoffRouter(lambda *a, **k: gateway.request(*a, **k),
                "synthetic-daemon-secret", lambda i: self.fail("competitor cannot launch")) for _ in range(2)) if contested else ()
            driver = HandoffDriver(router=router, runtime=runtime, request=gateway.request,
                daemon_token="synthetic-daemon-secret", daemon="synthetic-daemon", monitor=lambda: list(self.linear.comments),
                authority=rpc.authority, competitors=competitors, clock=self.h.clock)
            self.assertEqual(self.start(gateway)["status"], 200)
            settled = driver.run(NeverStop())
        state = gateway.handoff.snapshot()
        self.assertEqual(len(settled), 3)
        self.assertEqual(sum(m == "turn/start" for m, p in rpc.calls), 3)
        self.assertEqual(sum(e["type"] == "started" for e in events), 3)
        requests = [e for e in events if e["type"] == "request"]
        self.assertEqual(len(requests), 2)
        for request in requests:
            self.assertIn(request, state["audit"])
        self.assertIsNone(state["active"])
        self.assertFalse(state["held"])
        self.assertEqual(state["counters"]["QA>PLAN"], 1)
        self.assertEqual(len(state["launch_intents"]), 3)
        self.assertEqual(len(state["transitions"]), 3)
        if contested:
            self.assertEqual(len(validated), 2)
            self.assertEqual(len({(v["assignment"], v["version"]) for v in validated}), 1)
        before = deepcopy(state)
        for c in self.linear.comments:
            self.assertFalse(gateway.handoff.request("POST", "/v1/handoffs/claim", json={"comment": c},
                bearer="synthetic-daemon-secret")["body"]["accepted"])
        after = gateway.handoff.snapshot()
        for field in ("active", "version", "counters", "transitions", "launch_intents", "held"):
            self.assertEqual(before[field], after[field])

    def test_clean_driver_uses_actual_helper_registrations_and_native_signals(self):
        self.exercise(False)

    def test_contested_driver_races_two_independently_valid_registered_returns(self):
        self.exercise(True)


if __name__ == "__main__":
    unittest.main()
