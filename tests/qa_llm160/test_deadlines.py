"""Actual service boundaries: no cross-clock allowance for local deadlines."""

from copy import deepcopy
import os
import unittest
from urllib.parse import urlsplit
from uuid import uuid4

from support import command_data, handoff_data


def disposable(test):
    dsn = os.environ.get("S0_QA_DATABASE_URL", "")
    parsed = urlsplit(dsn)
    test.assertEqual(os.environ.get("S0_QA_DISPOSABLE"), "1")
    test.assertIn(parsed.scheme, ("postgres", "postgresql"))
    test.assertIn(parsed.hostname, ("localhost", "127.0.0.1", "postgres"))
    test.assertEqual(parsed.path, "/s0_qa")
    return dsn


class CommandDeadlineChecks(unittest.TestCase):
    def setUp(self):
        from s0_control import open_trial
        self.clock = command_data.Clock()
        self.claims = deepcopy(command_data.TOKENS["founder-token"])
        self.starts = []

        def verify(token):
            if token != "synthetic-founder":
                raise ValueError("synthetic invalid token")
            return deepcopy(self.claims)

        self.trial = open_trial(database_url=disposable(self), namespace="qa_" + uuid4().hex,
            clock=self.clock, dispatch=lambda c: self.starts.append(c), verify_oauth=verify,
            daemon_token="synthetic-daemon", scope=deepcopy(command_data.SCOPE))
        self.addCleanup(lambda: self.trial.close(drop=True))
        self.heartbeat()

    def request(self, method, path, body=None, token="synthetic-founder"):
        return self.trial.request(method, path, json=body, bearer=token)

    def heartbeat(self):
        self.assertLess(self.request("POST", "/v1/daemons/heartbeat", {"daemon": "daemon-a"},
                                     "synthetic-daemon")["status"], 300)

    def start(self, key="synthetic-key"):
        return self.request("POST", "/mcp/start_dt", {"key": key, "payload": deepcopy(command_data.PAYLOAD)})

    def accept(self, command):
        return self.request("POST", "/v1/commands/" + command + "/accept",
                            {"daemon": "daemon-a"}, "synthetic-daemon")

    def test_pending_deadline_remains_exactly_45_seconds(self):
        command = self.start()["body"]["command"]
        self.clock.value = 145
        self.heartbeat()  # Isolate expiry from an otherwise stale heartbeat.
        self.assertFalse(self.accept(command)["body"].get("accepted", False))
        status = self.request("POST", "/mcp/get_status", {"command": command})
        self.assertEqual(status["body"]["state"], "Expired")
        self.assertEqual(self.starts, [])

    def test_accept_just_before_local_expiry_is_not_prematurely_expired(self):
        command = self.start()["body"]["command"]
        self.clock.value = 144.999
        self.heartbeat()
        self.assertTrue(self.accept(command)["body"]["accepted"])

    def test_running_work_does_not_inherit_pending_expiry(self):
        command = self.start()["body"]["command"]
        self.assertTrue(self.accept(command)["body"]["accepted"])
        self.clock.value = 200
        self.heartbeat()
        self.assertEqual(self.request("POST", "/mcp/get_status", {"command": command})["body"]["state"], "Running")

    def test_same_server_heartbeat_freshness_stops_at_45_seconds(self):
        self.clock.value = 144.999
        self.assertLess(self.start()["status"], 300)
        self.clock.value = 145
        self.assertGreaterEqual(self.start("synthetic-next-key")["status"], 300)
        self.assertEqual(self.starts, [])

    def test_token_expiry_is_strict_without_a_ten_second_extension(self):
        self.claims["exp"] = 100.001
        self.assertLess(self.start()["status"], 300)
        self.clock.value = 100.001
        self.assertGreaterEqual(self.start("synthetic-expired-key")["status"], 300)
        self.assertEqual(self.starts, [])


class HandoffSettlementChecks(unittest.TestCase):
    def test_ten_seconds_elapsed_cannot_replace_terminal_and_idle_acknowledgment(self):
        from s0_handoff import open_trial
        clock, comments, starts = handoff_data.Clock(), {}, []

        def dispatch(intent):
            starts.append(deepcopy(intent))
            return {"thread": intent["thread"] or "synthetic-" + intent["role"],
                    "turn": "synthetic-turn-" + str(len(starts)), "state": "started"}

        trial = open_trial(database_url=disposable(self), namespace="qa143_" + uuid4().hex,
            scope=deepcopy(handoff_data.SCOPE), clock=clock, dispatch=dispatch,
            read_comment=lambda identifier: deepcopy(comments[identifier]),
            founder_token="synthetic-founder", daemon_token="synthetic-daemon")
        self.addCleanup(lambda: trial.close(drop=True))
        self.assertTrue(trial.start("synthetic-key", "synthetic-founder")["accepted"])
        trial.dispatch_ready("synthetic-daemon")
        active = trial.snapshot()["active"]
        c = handoff_data.comment(assignment=active["assignment"], session=active["session"])
        comments[c["id"]] = c
        token = trial.scoped_credential(active["assignment"])
        self.assertTrue(trial.register(c["id"], handoff_data.digest(c["body"]), token)["registered"])
        self.assertTrue(trial.claim(c["id"], "synthetic-daemon")["accepted"])
        clock.value += 10
        trial.dispatch_ready("synthetic-daemon")
        self.assertEqual(len(starts), 1)
        trial.settle(active["assignment"], "completed", False, "synthetic-daemon")
        trial.dispatch_ready("synthetic-daemon")
        self.assertEqual(len(starts), 1)
        trial.settle(active["assignment"], None, True, "synthetic-daemon")
        trial.dispatch_ready("synthetic-daemon")
        self.assertEqual(len(starts), 2)
        trial.dispatch_ready("synthetic-daemon")
        self.assertEqual(len(starts), 2)
        self.assertEqual(trial.snapshot()["counters"]["QA>PLAN"], 1)
