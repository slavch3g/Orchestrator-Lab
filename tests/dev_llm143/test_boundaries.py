from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
from threading import Barrier
import unittest

from support import Harness, assess, digest, evidence, receipted_evidence


class StorageChecks(unittest.TestCase):
    def setUp(self):
        self.h = Harness()
        self.addCleanup(self.h.close)

    def test_missing_bearer_is_not_the_trusted_credential_accessor(self):
        a = self.h.begin()
        c = self.h.put(a)
        self.assertFalse(self.h.client.register(c["id"], digest(c["body"]), None)["registered"])
        self.assertEqual(self.h.client.snapshot()["transitions"], [])

    def test_invalid_bearer_cannot_use_shared_linear_reader_or_hold_the_attempt(self):
        self.h.begin()
        reads = []
        def unavailable(identifier):
            reads.append(identifier)
            raise OSError("synthetic unavailable reader")
        self.h.client.service.read_comment = unavailable
        result = self.h.client.register("synthetic-foreign", "f" * 64, "synthetic-invalid")
        self.assertFalse(result["registered"])
        self.assertEqual(reads, [])
        self.assertFalse(self.h.client.snapshot()["held"])

    def test_body_sidecar_and_duplicate_json_keys_cannot_override_the_body(self):
        a = self.h.begin()
        token = self.h.client.scoped_credential(a["assignment"])
        for variant in ("sidecar", "duplicate"):
            c = self.h.put(a)
            if variant == "sidecar":
                c["payload"]["revision"] = "f" * 64
            else:
                c["body"] = c["body"].replace('"action": "refine"', '"action":"finish","action":"refine"')
            self.assertFalse(self.h.client.register(c["id"], digest(c["body"]), token)["registered"])

    def test_revocation_between_full_validation_and_transaction_prevents_claim(self):
        a, c, _ = self.h.registered()
        before = self.h.client.snapshot()
        response = self.h.client.claim(c["id"], "synthetic-daemon-secret",
            before_claim=lambda _: self.h.client.revoke_credential(a["assignment"]))
        after = self.h.client.snapshot()
        self.assertFalse(response["accepted"])
        for key in ("active", "version", "counters", "transitions", "launch_intents"):
            self.assertEqual(before[key], after[key])

    def test_lost_launch_ack_is_consumed_across_new_clients(self):
        def uncertain(intent):
            self.h.launches.append(deepcopy(intent))
            raise OSError("synthetic lost receipt")
        self.h.dispatch = uncertain
        self.h.begin()
        self.assertTrue(self.h.client.snapshot()["held"])
        other = self.h.open()
        try:
            other.dispatch_ready("synthetic-daemon-secret")
            self.assertEqual(len(self.h.launches), 1)
            self.assertEqual(other.snapshot()["launch_intents"][0]["state"], "dispatching")
        finally:
            other.close()

    def test_reservation_is_durable_before_the_callback_and_has_one_sender(self):
        self.assertTrue(self.h.client.start("synthetic-key", "synthetic-founder-secret")["accepted"])
        other = self.h.open()
        seen = []
        def dispatch(intent):
            persisted = other.snapshot()["launch_intents"]
            seen.append(persisted[0]["state"])
            return self.h.default_dispatch(intent)
        self.h.dispatch = dispatch
        try:
            with ThreadPoolExecutor(max_workers=2) as pool:
                list(pool.map(lambda c: c.dispatch_ready("synthetic-daemon-secret"), (self.h.client, other)))
            self.assertEqual(seen, ["dispatching"])
            self.assertEqual(len(self.h.launches), 1)
        finally:
            other.close()

    def test_terminal_then_idle_unlocks_only_the_existing_recipient_intent(self):
        a, c, _ = self.h.registered()
        self.assertTrue(self.h.client.claim(c["id"], "synthetic-daemon-secret")["accepted"])
        self.h.client.settle(a["assignment"], "completed", False, "synthetic-daemon-secret")
        self.h.client.dispatch_ready("synthetic-daemon-secret")
        self.assertEqual(len(self.h.launches), 1)
        self.h.client.settle(a["assignment"], None, True, "synthetic-daemon-secret")
        self.h.client.dispatch_ready("synthetic-daemon-secret")
        self.assertEqual(len(self.h.launches), 2)
        self.assertEqual(self.h.client.snapshot()["counters"]["QA>PLAN"], 1)

    def test_claim_storage_failure_rolls_back_all_transition_effects(self):
        _, c, _ = self.h.registered()
        before = self.h.client.snapshot()
        service = self.h.client.service
        def broken(*args, **kwargs):
            raise OSError("synthetic transaction failure")
        service.new_assignment = broken
        response = self.h.client.claim(c["id"], "synthetic-daemon-secret")
        after = self.h.client.snapshot()
        self.assertFalse(response["accepted"])
        self.assertTrue(after["held"])
        for key in ("active", "version", "counters", "transitions", "launch_intents"):
            self.assertEqual(after[key], before[key])

    def test_registered_read_outage_holds_without_automatic_retry(self):
        _, c, _ = self.h.registered()
        del self.h.comments[c["id"]]
        self.assertFalse(self.h.client.claim(c["id"], "synthetic-daemon-secret")["accepted"])
        self.assertTrue(self.h.client.snapshot()["held"])
        self.assertEqual(len(self.h.launches), 1)

    def test_restart_cannot_reset_founder_start_or_counter(self):
        self.h.begin()
        other = self.h.open()
        try:
            self.assertFalse(other.start("synthetic-new-key", "synthetic-founder-secret")["accepted"])
            self.assertEqual(other.snapshot()["version"], 1)
            self.assertEqual(len(other.snapshot()["launch_intents"]), 1)
        finally:
            other.close()

    def test_both_race_validations_are_durably_recorded_before_one_wins(self):
        a, first, token = self.h.registered()
        second = self.h.put(a, "synthetic-distinct", evidence=["synthetic-other-evidence"])
        self.assertTrue(self.h.client.register(second["id"], digest(second["body"]), token)["registered"])
        other, barrier = self.h.open(), Barrier(2, timeout=10)
        observed = []
        def overlap(state):
            observed.append(state)
            barrier.wait()
        try:
            with ThreadPoolExecutor(max_workers=2) as pool:
                futures = [pool.submit(client.claim, c["id"], "synthetic-daemon-secret", overlap)
                           for client, c in ((self.h.client, first), (other, second))]
                responses = [f.result(timeout=15) for f in futures]
            self.assertEqual(sum(r["accepted"] for r in responses), 1)
            self.assertEqual(len({(v["assignment"], v["version"]) for v in observed}), 1)
            audits = [a for a in self.h.client.snapshot()["audit"] if a["type"] == "validated"]
            self.assertEqual({a["payload"]["comment"] for a in audits}, {first["id"], second["id"]})
        finally:
            other.close()

    def test_runtime_events_are_sanitized_and_cannot_forge_service_acceptance(self):
        a = self.h.begin()
        s = self.h.client.service
        event = {**{k: s.scope[k] for k in ("issue", "dt", "attempt", "workflow", "fixture")},
            "id": "synthetic-event", "assignment": a["assignment"], "thread": a["thread"], "turn": a["turn"],
            "source": "runtime", "type": "usage", "severity": "Info", "time": 100,
            "payload": {"tokens": 13, "authorization": "Bearer synthetic-canary"}}
        response = s.request("POST", "/v1/handoffs/events", json={"events": [event]}, bearer="synthetic-daemon-secret")
        self.assertEqual(response["status"], 200)
        self.assertNotIn("synthetic-canary", json.dumps(s.snapshot()["audit"]))
        event.update(id="synthetic-forgery", type="claimed")
        self.assertGreaterEqual(s.request("POST", "/v1/handoffs/events", json={"events": [event]},
            bearer="synthetic-daemon-secret")["status"], 300)

    def test_scoped_helper_authorization_is_revocable_and_operation_bound(self):
        a = self.h.begin()
        s = self.h.client.service
        data = {"assignment": a["assignment"], "operation": "activate", "revision": s.scope["revision"]}
        token = self.h.client.scoped_credential(a["assignment"])
        self.assertEqual(s.request("POST", "/v1/handoffs/helper_authorize", json=data, bearer=token)["status"], 200)
        for operation in ("start_dt", "revise_rule", "approve"):
            self.assertGreaterEqual(s.request("POST", "/v1/handoffs/helper_authorize",
                json={**data, "operation": operation}, bearer=token)["status"], 300)
        self.h.client.revoke_credential(a["assignment"])
        self.assertGreaterEqual(s.request("POST", "/v1/handoffs/helper_authorize", json=data, bearer=token)["status"], 300)


class ReceiptProofChecks(unittest.TestCase):
    def test_two_bound_registration_receipts_pass_contested_evidence(self):
        self.assertEqual(assess(receipted_evidence())["verdict"], "PASS")

    def test_loser_registration_boolean_is_not_a_persisted_receipt(self):
        r = receipted_evidence()
        self.assertEqual(assess(r)["verdict"], "PASS")
        del r["race"]["submissions"][1]["receipt"]
        self.assertEqual(assess(r)["verdict"], "HOLD")

    def test_wrong_loser_receipt_or_reused_winner_receipt_holds(self):
        for field, value in (("comment", "synthetic-foreign"), ("assignment", "synthetic-foreign"),
                             ("digest", "0" * 64), ("persisted", False)):
            r = receipted_evidence()
            self.assertEqual(assess(r)["verdict"], "PASS")
            r["race"]["submissions"][1]["receipt"][field] = value
            self.assertEqual(assess(r)["verdict"], "HOLD")
        r = receipted_evidence()
        self.assertEqual(assess(r)["verdict"], "PASS")
        r["race"]["submissions"][1]["receipt"] = deepcopy(r["race"]["submissions"][0]["receipt"])
        self.assertEqual(assess(r)["verdict"], "HOLD")

    def test_boolean_only_contested_evidence_cannot_be_promoted(self):
        r = evidence(True)
        self.assertEqual(assess(r)["verdict"], "PASS")
        for submission in r["race"]["submissions"]:
            submission.pop("receipt", None)
        self.assertEqual(assess(r)["verdict"], "HOLD")


if __name__ == "__main__":
    unittest.main()
