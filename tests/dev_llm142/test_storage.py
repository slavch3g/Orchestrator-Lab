from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import unittest

from support import Harness, SCOPE


class StorageChecks(unittest.TestCase):
    def setUp(self):
        self.h = Harness()
        self.addCleanup(self.h.close)

    def test_sixteen_concurrent_deliveries_two_clients_only_one_effect(self):
        command = self.h.created()
        other = self.h.open()
        self.addCleanup(other.close)
        with ThreadPoolExecutor(max_workers=16) as pool:
            list(pool.map(lambda n: (self.h.trial if n % 2 else other).poll_once([command, command]), range(16)))
        self.assertEqual(len(self.h.starts), 1)
        self.assertEqual(self.h.status(command)["state"], "Succeeded")

    def test_claim_receipt_loss_reopen_cannot_dispatch_running_command(self):
        command = self.h.created()
        claim = self.h.call(f"/v1/commands/{command}/accept", {"daemon": "daemon-a"})
        self.assertTrue(claim["body"]["accepted"])
        other = self.h.open()
        self.addCleanup(other.close)
        other.poll_once([command])
        self.assertEqual(self.h.starts, [])
        self.assertEqual(self.h.status(command)["state"], "Running")

    def test_result_requires_the_winning_claim_secret(self):
        command = self.h.created()
        claim = self.h.call(f"/v1/commands/{command}/accept", {"daemon": "daemon-a"})["body"]
        data = {"daemon": "daemon-a", "state": "Succeeded", "result": self.h.dispatch(claim["command"])}
        self.assertEqual(self.h.call(f"/v1/commands/{command}/result", data)["status"], 409)
        data["claim_token"] = "wrong-claim"
        self.assertEqual(self.h.call(f"/v1/commands/{command}/result", data)["status"], 409)
        data["claim_token"] = claim["claim_token"]
        self.assertEqual(self.h.call(f"/v1/commands/{command}/result", data)["status"], 200)
        self.assertEqual(self.h.call(f"/v1/commands/{command}/result", data)["status"], 409)

    def test_second_key_cannot_create_concurrent_running_probe(self):
        first = self.h.created()
        second = self.h.start("other-key")["body"]["command"]
        self.assertTrue(self.h.call(f"/v1/commands/{first}/accept", {"daemon": "daemon-a"})["body"]["accepted"])
        self.assertEqual(self.h.call(f"/v1/commands/{second}/accept", {"daemon": "daemon-a"})["status"], 409)

    def test_revocation_is_durable_across_clients(self):
        command = self.h.created()
        self.h.trial.revoke_consent("synthetic-consent")
        other = self.h.open()
        self.addCleanup(other.close)
        self.assertEqual(self.h.start(trial=other)["status"], 403)
        other.poll_once([command])
        self.assertEqual(self.h.starts, [])

    def test_persisted_scope_drift_refused_on_reopen(self):
        changed = deepcopy(SCOPE)
        changed["permission_digest"] = "changed-permissions"
        with self.assertRaises(ValueError):
            self.h.open(scope=changed)
        changed["consent"] = "foreign-consent"
        with self.assertRaises(ValueError):
            self.h.open(scope=changed)

    def test_command_never_outlives_founder_token_authority(self):
        self.h.claims["exp"] = 105
        command = self.h.created()
        self.h.now = 105
        self.assertEqual(self.h.call(f"/v1/commands/{command}/accept", {"daemon": "daemon-a"})["status"], 410)
        self.h.claims["exp"] = 1000
        self.assertEqual(self.h.status(command)["state"], "Expired")

    def test_expiry_boundary_is_45_seconds_and_survives_refused_accept(self):
        command = self.h.created()
        self.h.now += 45
        self.h.call("/v1/daemons/heartbeat", {"daemon": "daemon-a"})
        self.assertEqual(self.h.call(f"/v1/commands/{command}/accept", {"daemon": "daemon-a"})["status"], 410)
        self.assertEqual(self.h.status(command)["state"], "Expired")
        self.h.trial.poll_once([command])
        self.assertEqual(self.h.starts, [])

    def test_offline_boundary_refuses_new_work_at_45_seconds(self):
        self.h.created()
        self.h.now += 45
        self.assertEqual(self.h.start("new-key")["status"], 503)

    def test_daemon_cannot_forge_service_authorization_evidence(self):
        command = self.h.created()
        event = {"id": "synthetic-event", "command": command, "daemon": "daemon-a", "source": "service",
                 "category": "authorization", "severity": "Info", "type": "authorized", "time": 100, "payload": {}}
        self.assertEqual(self.h.call("/v1/events", {"events": [event]})["status"], 403)

    def test_conflicting_event_id_does_not_replace_original(self):
        command = self.h.created()
        event = {"id": "synthetic-event", "command": command, "daemon": "daemon-a", "source": "runtime",
                 "category": "execution", "severity": "Info", "type": "diagnostic", "time": 100, "payload": {"output": "safe-output"}}
        self.assertEqual(self.h.call("/v1/events", {"events": [event]})["status"], 200)
        event["payload"]["output"] = "replacement"
        self.assertEqual(self.h.call("/v1/events", {"events": [event]})["status"], 409)
        self.assertEqual([e for e in self.h.status(command)["events"] if e["id"] == "synthetic-event"][0]["payload"]["output"], "safe-output")

    def test_lost_result_ack_does_not_repeat_effect_even_from_fresh_poller(self):
        command = self.h.created()
        original = self.h.trial.poller.request
        def lose_ack(method, path, **kwargs):
            response = original(method, path, **kwargs)
            if path.endswith("/result"):
                raise OSError("synthetic lost response after commit")
            return response
        self.h.trial.poller.request = lose_ack
        self.h.trial.poll_once([command])
        self.assertTrue(self.h.trial.poller.held)
        self.assertEqual(self.h.status(command)["state"], "Succeeded")
        other = self.h.open()
        self.addCleanup(other.close)
        other.poll_once([command])
        self.assertEqual(len(self.h.starts), 1)

    def test_callback_output_cannot_bypass_redaction_into_postgres(self):
        command = self.h.created()
        original = self.h.dispatch
        def dispatch(value):
            result = original(value)
            result.update(access_token="synthetic-secret", prompt="synthetic-private-prompt", reasoning="synthetic-private-reasoning")
            return result
        self.h.trial.poller.dispatch = dispatch
        self.h.trial.poll_once([command])
        result = self.h.status(command)["result"]
        for field in ("access_token", "prompt", "reasoning"):
            self.assertEqual(result[field], "[redacted]")
        self.assertEqual(result["output"], "synthetic-challenge: 2")

    def test_false_completed_result_is_never_succeeded(self):
        command = self.h.created()
        self.h.trial.poller.dispatch = lambda value: {"state": "completed", "challenge": "foreign"}
        self.h.trial.poll_once([command])
        self.assertTrue(self.h.trial.poller.held)
        self.assertEqual(self.h.status(command)["state"], "Running")
