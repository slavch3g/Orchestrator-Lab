"""Application/daemon boundary tests. All candidate storage must be disposable PG."""

from concurrent.futures import ThreadPoolExecutor
import importlib
import json
import os
import unittest
from urllib.parse import urlsplit
from uuid import uuid4

from fixtures import CANARY, Clock, PAYLOAD, SCOPE, TOKENS, clone


class ControlChecks(unittest.TestCase):
    def setUp(self):
        # No fallback implementation and no skip if the implementation/PG is absent.
        self.module = importlib.import_module("s0_control")
        self.dsn = os.environ.get("S0_QA_DATABASE_URL", "")
        parsed = urlsplit(self.dsn)
        if (os.environ.get("S0_QA_DISPOSABLE") != "1"
                or parsed.scheme not in ("postgres", "postgresql")
                or parsed.hostname not in ("localhost", "127.0.0.1", "postgres")
                or parsed.path != "/s0_qa"):
            self.fail("explicit disposable local s0_qa PostgreSQL required")
        self.clock, self.starts, self.tokens = Clock(), [], clone(TOKENS)
        self.namespace = "qa_" + uuid4().hex
        self.trial = self.open_trial()
        self.addCleanup(lambda: self.trial.close(drop=True))

    def verify(self, token):
        if token not in self.tokens:
            raise ValueError("synthetic invalid OAuth signature")
        return clone(self.tokens[token])

    def dispatch(self, command):
        self.starts.append(clone(command))
        return {"thread": "synthetic-thread", "turn": "synthetic-turn",
                "state": "completed", "challenge": command["challenge"],
                "output": command["challenge"] + ": 2", "model": None, "effort": None,
                "usage": {"input_tokens": 9, "output_tokens": 4}, "duration": 2.0}

    def open_trial(self):
        return self.module.open_trial(database_url=self.dsn, namespace=self.namespace,
                                      clock=self.clock, dispatch=self.dispatch,
                                      verify_oauth=self.verify, daemon_token="daemon-token",
                                      scope=clone(SCOPE))

    def request(self, method, path, body=None, token="founder-token", trial=None, tls=True):
        response = (self.trial if trial is None else trial).request(
            method, path, json=clone(body), bearer=token, tls=tls)
        self.assertIsInstance(response["status"], int)
        self.assertIsInstance(response["body"], dict)
        return response

    def heartbeat(self):
        response = self.request("POST", "/v1/daemons/heartbeat", {"daemon": "daemon-a"}, "daemon-token")
        self.assertLess(response["status"], 300)

    def start(self, key="key-a", payload=None, token="founder-token", trial=None):
        return self.request("POST", "/mcp/start_dt",
                            {"key": key, "payload": clone(PAYLOAD if payload is None else payload)},
                            token, trial=trial)

    def pending(self):
        response = self.request("GET", "/v1/commands/pending", token="daemon-token")
        self.assertLess(response["status"], 300)
        return response["body"]["commands"]

    def status(self, command):
        response = self.request("POST", "/mcp/get_status", {"command": command})
        self.assertLess(response["status"], 300)
        return response["body"]

    def stored_text(self):
        # Inspect disposable PostgreSQL independently of get_status.
        import psycopg
        from psycopg import sql
        with psycopg.connect(self.dsn) as connection:
            tables = connection.execute(
                "SELECT tablename FROM pg_tables WHERE schemaname = %s", (self.namespace,)).fetchall()
            self.assertTrue(tables, "candidate must persist in its isolated PostgreSQL schema")
            rows = []
            for (table,) in tables:
                query = sql.SQL("SELECT row_to_json(t)::text FROM {}.{} AS t").format(
                    sql.Identifier(self.namespace), sql.Identifier(table))
                rows.extend(row[0] for row in connection.execute(query).fetchall())
        return "\n".join(rows)

    def created(self):
        self.heartbeat()
        response = self.start()
        self.assertLess(response["status"], 300)
        self.assertEqual(response["body"]["state"], "Pending")
        return response["body"]["command"]

    def refused(self, response):
        self.assertIn(response["status"], (400, 401, 403, 409, 410, 503))
        self.assertEqual(self.starts, [])

    def test_authenticated_start_one_claim_one_turn_and_persisted_status(self):
        command = self.created()
        self.assertEqual(len(self.pending()), 1)
        self.trial.poll_once()
        self.assertEqual(len(self.starts), 1)
        result = self.status(command)
        self.assertEqual(result["state"], "Succeeded")
        self.assertEqual(result["command"], command)
        self.assertEqual(result["result"]["output"], "synthetic-challenge: 2")
        self.assertEqual(result["result"]["usage"], {"input_tokens": 9, "output_tokens": 4})
        self.assertEqual(result["result"]["duration"], 2.0)
        self.assertTrue(result["fresh"])
        self.assertLessEqual(result["updated_at"], result["observed_at"])
        self.assertEqual(self.pending(), [])
        self.assertIn(command, self.stored_text())
        self.assertIn("synthetic-challenge: 2", self.stored_text())

    def test_same_key_replay_before_and_after_completion_is_same_command(self):
        command = self.created()
        self.assertEqual(self.start()["body"]["command"], command)
        self.trial.poll_once()
        self.assertEqual(self.start()["body"]["command"], command)
        self.trial.poll_once()
        self.assertEqual(len(self.starts), 1)

    def test_changed_payload_under_key_is_conflict_without_second_effect(self):
        self.created()
        changed = clone(PAYLOAD)
        changed["challenge"] = "different-challenge"
        response = self.start(payload=changed)
        self.assertEqual(response["status"], 409)
        self.assertEqual(len(self.pending()), 1)
        self.assertEqual(self.starts, [])

    def test_duplicate_delivery_cannot_dispatch_twice(self):
        command = self.created()
        self.trial.poll_once(deliveries=[command, command])
        self.trial.poll_once(deliveries=[command])
        self.assertEqual(len(self.starts), 1)
        self.assertEqual(self.status(command)["state"], "Succeeded")

    def test_claim_is_atomic_across_independent_postgres_connections(self):
        command = self.created()
        other = self.open_trial()
        try:
            def claim(n):
                client = self.trial if n % 2 else other
                return self.request("POST", "/v1/commands/" + command + "/accept",
                                    {"daemon": "daemon-a"}, "daemon-token", trial=client)
            with ThreadPoolExecutor(max_workers=8) as pool:
                responses = list(pool.map(claim, range(16)))
            self.assertEqual(sum(r["body"].get("accepted") is True for r in responses), 1)
            self.assertEqual(self.status(command)["state"], "Running")
            self.assertEqual(self.starts, [])
        finally:
            other.close(drop=False)

    def test_same_key_creation_is_atomic_across_independent_connections(self):
        self.heartbeat()
        other = self.open_trial()
        try:
            with ThreadPoolExecutor(max_workers=8) as pool:
                responses = list(pool.map(lambda n: self.start(trial=self.trial if n % 2 else other), range(16)))
            self.assertTrue(all(r["status"] < 300 for r in responses))
            self.assertEqual(len({r["body"]["command"] for r in responses}), 1)
            self.assertEqual(len(self.pending()), 1)
            self.assertEqual(self.starts, [])
        finally:
            other.close(drop=False)

    def test_durable_result_reopened_by_separate_application_client(self):
        command = self.created()
        self.trial.poll_once()
        other = self.open_trial()
        try:
            response = self.request("POST", "/mcp/get_status", {"command": command}, trial=other)
            self.assertEqual(response["body"]["state"], "Succeeded")
            other.poll_once(deliveries=[command])
            self.assertEqual(len(self.starts), 1)
        finally:
            other.close(drop=False)

    def test_oauth_missing_invalid_or_agent_and_daemon_founder_impersonation_denied(self):
        self.heartbeat()
        for token in (None, "invalid-token", "agent-token", "daemon-token"):
            with self.subTest(token=token):
                self.refused(self.start(token=token))
        self.assertEqual(self.pending(), [])

    def test_invalid_claims_and_missing_or_revoked_consent_have_zero_effects(self):
        self.heartbeat()
        original = clone(self.tokens["founder-token"])
        for field, value in (("iss", "https://wrong.invalid"), ("aud", "wrong-audience"),
                             ("sub", "other-founder"), ("scopes", ["get_status"]),
                             ("exp", 99), ("revoked", True), ("consent", None),
                             ("consent", "wrong-consent")):
            self.tokens["founder-token"] = clone(original)
            self.tokens["founder-token"][field] = value
            self.refused(self.start())
            self.assertEqual(self.pending(), [])

    def test_command_scope_binding_and_wrong_role_or_settings_are_refused(self):
        self.heartbeat()
        for field in ("issue", "repo", "target", "permission_digest", "consent", "daemon",
                      "role", "model", "effort", "fixture"):
            payload = clone(PAYLOAD)
            payload[field] = "unauthorized"
            self.refused(self.start(payload=payload))
            self.assertEqual(self.pending(), [])

    def test_transport_requires_tls(self):
        self.heartbeat()
        self.refused(self.request("POST", "/mcp/start_dt", {"key": "key-a", "payload": PAYLOAD}, tls=False))
        self.assertEqual(self.pending(), [])

    def test_daemon_routes_require_dedicated_service_credential(self):
        command = self.created()
        for token in (None, "invalid-token", "founder-token", "agent-token"):
            for method, route, body in [
                ("POST", "/v1/daemons/heartbeat", {"daemon": "daemon-a"}),
                ("GET", "/v1/commands/pending", None),
                ("POST", "/v1/commands/" + command + "/accept", {"daemon": "daemon-a"}),
                ("POST", "/v1/commands/" + command + "/result", {"state": "Succeeded"}),
                ("POST", "/v1/events", {"events": []}),
            ]:
                with self.subTest(token=token, route=route):
                    self.refused(self.request(method, route, body, token))
        self.assertEqual(self.status(command)["state"], "Pending")

    def test_wrong_daemon_cannot_claim_or_report_result(self):
        command = self.created()
        self.refused(self.request("POST", "/v1/commands/" + command + "/accept",
                                  {"daemon": "daemon-b"}, "daemon-token"))
        self.refused(self.request("POST", "/v1/commands/" + command + "/result",
                                  {"daemon": "daemon-b", "state": "Succeeded"}, "daemon-token"))
        self.assertEqual(self.status(command)["state"], "Pending")

    def test_get_status_is_authenticated_and_scope_checked(self):
        command = self.created()
        for token in (None, "invalid-token", "agent-token", "daemon-token"):
            self.refused(self.request("POST", "/mcp/get_status", {"command": command}, token))
        self.tokens["founder-token"]["scopes"] = ["start_dt"]
        self.refused(self.request("POST", "/mcp/get_status", {"command": command}))

    def test_consent_revocation_rechecked_on_replay_and_accept(self):
        command = self.created()
        self.tokens["founder-token"]["revoked"] = True
        self.refused(self.start())
        # No start may be inferred from a formerly valid authorization snapshot.
        self.trial.revoke_consent("synthetic-consent")
        self.refused(self.request("POST", "/v1/commands/" + command + "/accept",
                                  {"daemon": "daemon-a"}, "daemon-token"))
        self.trial.poll_once()
        self.assertEqual(self.starts, [])

    def test_offline_start_refused_and_defaults_are_exact(self):
        self.assertEqual(self.trial.defaults,
                         {"poll_seconds": 2, "heartbeat_seconds": 15,
                          "offline_seconds": 45, "pending_expiry_seconds": 45})
        self.refused(self.start())
        self.heartbeat()
        self.clock.advance(46)
        self.refused(self.start())
        self.assertEqual(self.pending(), [])

    def test_fresh_health_before_deadline_accepts_but_expired_pending_never_runs(self):
        command = self.created()
        self.clock.advance(44)
        self.heartbeat()
        self.assertEqual(self.status(command)["state"], "Pending")
        self.clock.advance(2)
        self.trial.poll_once(deliveries=[command])
        self.assertEqual(self.status(command)["state"], "Expired")
        self.assertEqual(self.starts, [])
        self.heartbeat()
        self.trial.poll_once(deliveries=[command])
        self.assertEqual(self.starts, [])

    def test_stale_health_refuses_claim_and_expired_command_cannot_be_revived(self):
        command = self.created()
        self.clock.advance(46)
        self.refused(self.request("POST", "/v1/commands/" + command + "/accept",
                                  {"daemon": "daemon-a"}, "daemon-token"))
        self.heartbeat()
        self.refused(self.request("POST", "/v1/commands/" + command + "/accept",
                                  {"daemon": "daemon-a"}, "daemon-token"))
        self.assertEqual(self.status(command)["state"], "Expired")

    def test_running_command_is_not_subject_to_pending_expiry(self):
        command = self.created()
        response = self.request("POST", "/v1/commands/" + command + "/accept",
                                {"daemon": "daemon-a"}, "daemon-token")
        self.assertTrue(response["body"]["accepted"])
        self.clock.advance(100)
        self.assertEqual(self.status(command)["state"], "Running")

    def test_uncertain_dispatch_never_automatically_restarts(self):
        command = self.created()
        # A callback can have started the runtime before losing its result.
        def uncertain(value):
            self.starts.append(clone(value))
            raise OSError("synthetic outcome loss")
        self.trial.close(drop=False)
        self.trial = self.module.open_trial(
            database_url=self.dsn, namespace=self.namespace, clock=self.clock,
            dispatch=uncertain, verify_oauth=self.verify, daemon_token="daemon-token", scope=clone(SCOPE))
        try:
            self.trial.poll_once()
        except self.module.UncertainDispatch:
            pass
        self.assertEqual(len(self.starts), 1)
        self.heartbeat()
        self.trial.poll_once(deliveries=[command])
        self.assertEqual(len(self.starts), 1)
        self.assertNotEqual(self.status(command)["state"], "Succeeded")

    def test_terminal_state_cannot_be_overwritten_or_restarted(self):
        command = self.created()
        self.trial.poll_once()
        previous = self.status(command)["result"]
        response = self.request("POST", "/v1/commands/" + command + "/result",
                                {"daemon": "daemon-a", "state": "Failed", "result": "replacement"},
                                "daemon-token")
        self.assertGreaterEqual(response["status"], 400)
        self.assertEqual(self.status(command)["result"], previous)
        self.trial.poll_once(deliveries=[command])
        self.assertEqual(len(self.starts), 1)

    def test_redaction_before_persistence_preserves_safe_output(self):
        raw = {"type": "error", "source": "runtime", "payload": {
            "access_token": CANARY, "nested": {"authorization": "Bearer " + CANARY},
            "prompt": "private-prompt-synthetic", "reasoning": "private-reasoning-synthetic",
            "error": "Bearer " + CANARY, "cwd": "/Users/synthetic/private-checkout",
            "output": "safe-output", "usage": {"input_tokens": 9}}}
        safe = self.module.sanitize_event(raw)
        encoded = json.dumps(safe)
        for secret in (CANARY, "private-prompt-synthetic", "private-reasoning-synthetic",
                       "/Users/synthetic/private-checkout"):
            self.assertNotIn(secret, encoded)
        self.assertIn("safe-output", encoded)
        self.assertIn("input_tokens", encoded)

    def test_event_ingestion_deduplicates_and_stored_rows_are_sanitized(self):
        command = self.created()
        event = {"id": "synthetic-redaction-event", "time": self.clock(),
                 "command": command, "daemon": "daemon-a", "source": "runtime",
                 "category": "execution", "type": "error", "severity": "Error",
                 "payload": {"access_token": CANARY, "error": "Bearer " + CANARY,
                             "prompt": "private-prompt-synthetic", "output": "safe-output"}}
        for _ in range(2):
            response = self.request("POST", "/v1/events", {"events": [event]}, "daemon-token")
            self.assertLess(response["status"], 300)
        stored = self.stored_text()
        for secret in (CANARY, "private-prompt-synthetic"):
            self.assertNotIn(secret, stored)
        self.assertIn("safe-output", stored)
        visible = self.status(command)["events"]
        self.assertEqual(sum(row["id"] == event["id"] for row in visible), 1)


if __name__ == "__main__":
    unittest.main()
