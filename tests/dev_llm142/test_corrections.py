"""DEV regressions for lock-delayed claims, active health and native redelivery."""

from concurrent.futures import ThreadPoolExecutor
from queue import Empty, Queue
import threading
import time
import unittest

import psycopg
from psycopg import sql

from s0_contract import EvidenceError
from support import Harness
from test_probe import RPC, command, probe


class ClaimClockChecks(unittest.TestCase):
    def harness(self):
        h = Harness()
        self.addCleanup(h.close)
        return h

    def blocked(self, h, table, action, release_at):
        """Prove a real separate connection is waiting before advancing time."""
        entered = threading.Event()
        service = h.trial.service
        original = service.authorization
        backend = []
        def authorization(conn):
            backend.append(conn.info.backend_pid)
            entered.set()
            return original(conn)
        service.authorization = authorization
        with psycopg.connect(h.dsn) as blocker:
            blocker.execute(sql.SQL("SET LOCAL search_path TO {}, pg_catalog").format(sql.Identifier(h.namespace)))
            blocker.execute(sql.SQL("SELECT * FROM {} FOR UPDATE").format(sql.Identifier(table)))
            with ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(action)
                try:
                    self.assertTrue(entered.wait(5))
                    deadline = time.monotonic() + 5
                    while True:
                        blocker.execute("SELECT pg_stat_clear_snapshot()")
                        waiting = blocker.execute("SELECT %s = ANY(pg_blocking_pids(%s))",
                                                  (blocker.info.backend_pid, backend[0])).fetchone()[0]
                        if waiting:
                            break
                        self.assertLess(time.monotonic(), deadline, "claim did not wait on the intended real lock")
                        time.sleep(.005)
                    self.assertFalse(future.done())
                    h.now = release_at
                finally:
                    blocker.commit()
                return future.result(5)

    def test_poller_lock_crossings_before_at_and_after_expiry(self):
        for table in ("consent_records", "daemons", "commands"):
            for released in (144.9995, 145, 146):
                with self.subTest(table=table, released=released):
                    h = self.harness()
                    cid = h.created()
                    h.now = 144.999
                    h.call("/v1/daemons/heartbeat", {"daemon": "daemon-a"})
                    h.trial.poller.last_heartbeat = h.now
                    self.blocked(h, table, lambda: h.trial.poll_once([cid]), released)
                    if released >= 145:
                        # Expired must already be durable, before status maintenance.
                        with h.trial.service.connection() as conn:
                            self.assertEqual(conn.execute("SELECT state FROM commands WHERE id=%s", (cid,)).fetchone()["state"], "Expired")
                    status = h.status(cid)
                    self.assertEqual(len(h.starts), int(released < 145))
                    self.assertEqual(status["state"], "Succeeded" if released < 145 else "Expired")
                    self.assertEqual(h.trial.poller.held, released >= 145)

    def test_direct_accept_lock_crossings_preserve_current_transition_time(self):
        for released in (144.9995, 145, 146):
            with self.subTest(released=released):
                h = self.harness()
                cid = h.created()
                h.now = 144.999
                h.call("/v1/daemons/heartbeat", {"daemon": "daemon-a"})
                response = self.blocked(h, "consent_records",
                    lambda: h.call(f"/v1/commands/{cid}/accept", {"daemon": "daemon-a"}), released)
                self.assertEqual(response["body"].get("accepted", False), released < 145)
                self.assertEqual(response["status"], 200 if released < 145 else 410)
                self.assertEqual(h.status(cid)["updated_at"], released)
                self.assertEqual(h.starts, [])

    def test_health_is_rechecked_after_daemon_lock_wait(self):
        h = self.harness()
        cid = h.created()
        with h.trial.service.connection() as conn:
            conn.execute("UPDATE daemons SET heartbeat=80")
        h.now = 124.999
        response = self.blocked(h, "daemons",
            lambda: h.call(f"/v1/commands/{cid}/accept", {"daemon": "daemon-a"}), 125)
        self.assertEqual(response["status"], 503)
        self.assertEqual(h.status(cid)["state"], "Pending")
        self.assertEqual(h.starts, [])

    def test_founder_token_expiry_after_lock_wait_cannot_create_work(self):
        h = self.harness()
        h.created()
        h.now, h.claims["exp"] = 124.999, 125
        response = self.blocked(h, "consent_records", lambda: h.start("other-key"), 125)
        self.assertEqual(response["status"], 403)
        with h.trial.service.connection() as conn:
            self.assertEqual(conn.execute("SELECT count(*) AS n FROM commands").fetchone()["n"], 1)

    def test_original_command_token_deadline_is_rechecked_after_lock_wait(self):
        h = self.harness()
        h.claims["exp"] = 105
        cid = h.created()
        h.now = 104.999
        response = self.blocked(h, "commands",
            lambda: h.call(f"/v1/commands/{cid}/accept", {"daemon": "daemon-a"}), 105)
        self.assertEqual(response["status"], 410)
        self.assertEqual(h.starts, [])


class ActiveHealthChecks(unittest.TestCase):
    def setUp(self):
        self.h = Harness()
        self.addCleanup(self.h.close)

    def slow_turn(self, fail_at=None, claim_delay=0):
        h = self.h
        cid = h.created()
        second = h.start("other-key")["body"]["command"]
        ticks, completed, scheduled = Queue(), threading.Event(), threading.Event()
        heartbeat_times, statuses = [], []
        poller, original_request = h.trial.poller, h.trial.poller.request
        def wait(stopped, seconds):
            self.assertGreaterEqual(seconds, 0)
            self.assertLessEqual(seconds, 15)
            deadline = h.now + seconds
            scheduled.set()
            completed.set()  # Previous heartbeat and local bookkeeping finished.
            if seconds == 0:
                return False
            while not stopped.is_set():
                try:
                    ticks.get(timeout=.01)
                    if h.now >= deadline:
                        return False
                except Empty:
                    continue
            return True
        poller.heartbeat_wait = wait
        def request(method, path, **kwargs):
            if claim_delay and path.endswith("/accept") and h.now == 100:
                h.now += claim_delay
            if path == "/v1/daemons/heartbeat":
                heartbeat_times.append(h.now)
                try:
                    if h.now == fail_at:
                        raise OSError("synthetic heartbeat loss")
                    return original_request(method, path, **kwargs)
                finally:
                    if h.now == fail_at:
                        completed.set()
            return original_request(method, path, **kwargs)
        poller.request = request
        original_dispatch = h.dispatch
        def dispatch(value):
            self.assertTrue(scheduled.wait(2), "heartbeat scheduler did not start")
            for at in (115, 130, 145):
                h.now = at
                completed.clear()
                ticks.put(at)
                self.assertTrue(completed.wait(2), "no heartbeat while dispatch is active")
                if fail_at == at:
                    deadline = time.monotonic() + 2
                    while not poller.held:
                        self.assertLess(time.monotonic(), deadline)
                        time.sleep(.001)
                    break
                status = h.status(cid)
                statuses.append(status)
                self.assertEqual(status["state"], "Running")
                self.assertTrue(status["daemon_online"])
            h.now = 131 if fail_at else 146
            result = original_dispatch(value)
            return {**result, "usage": {"input_tokens": 9, "output_tokens": 4}, "duration": h.now - 100}
        poller.dispatch = dispatch
        h.trial.poll_once([cid, second] if fail_at else [cid])
        # Assertions in a dispatch callback are intentionally held by production;
        # check settlement outside it so a swallowed test failure cannot pass.
        self.assertEqual(h.status(cid)["state"], "Succeeded")
        self.assertEqual(len(h.starts), 1)
        self.assertEqual(heartbeat_times, [100, 115, 130] if fail_at else [100, 115, 130, 145])
        self.assertEqual(h.status(cid)["result"]["usage"], {"input_tokens": 9, "output_tokens": 4})
        self.assertEqual(poller.held, fail_at is not None)
        return cid, second, statuses

    def test_slow_turn_keeps_15_second_health_and_never_expires_running(self):
        cid, _, statuses = self.slow_turn()
        self.assertEqual(len(statuses), 3)
        self.assertTrue(self.h.status(cid)["daemon_online"])
        self.assertEqual(self.h.status(cid)["result"]["duration"], 46)

    def test_heartbeat_loss_allows_only_current_turn_and_holds_after_reconnect(self):
        cid, second, _ = self.slow_turn(fail_at=130)
        self.assertTrue(self.h.trial.poller.held)
        self.assertEqual(self.h.status(second)["state"], "Pending")
        self.h.call("/v1/daemons/heartbeat", {"daemon": "daemon-a"})
        self.h.trial.poll_once([second, cid])
        self.assertEqual(len(self.h.starts), 1)
        self.assertEqual(self.h.status(second)["state"], "Pending")

    def test_slow_claim_does_not_restart_the_heartbeat_deadline(self):
        _, _, statuses = self.slow_turn(claim_delay=10)
        self.assertEqual(len(statuses), 3)


class StartRedeliveryChecks(unittest.TestCase):
    def run_duplicate(self, early, idle_first, changed=None, reported=False):
        class Redelivered(RPC):
            def frame(self, method, params, number=None):
                frame = super().frame(method, params, number)
                if reported and method == "turn/started":
                    frame["params"]["turn"].update(model="gpt-6.1-sol", effort="high")
                return frame
            def call(self, method, params):
                response = super().call(method, params)
                if method == "turn/start":
                    frame = self.frame("turn/started", {"turn": {"id": "synthetic-turn", "status": "inProgress"}})
                    if changed:
                        changed(frame)
                    self.frames.insert(0 if early else 1, frame)
                return response
        rpc, events = Redelivered(early_start=early, idle_first=idle_first), []
        actor = probe(rpc, events)
        if changed:
            with self.assertRaises((EvidenceError, ValueError)):
                actor(command())
        else:
            result = actor(command())
            self.assertEqual(result["state"], "completed")
            self.assertEqual(result["usage"], {"inputTokens": 9, "outputTokens": 4})
            self.assertEqual(result["duration"], 2.0)
            self.assertEqual(result["model"], "gpt-6.1-sol" if reported else None)
            self.assertEqual(result["effort"], "high" if reported else None)
        self.assertEqual(sum(m == "turn/start" for m, _ in rpc.calls), 1)
        self.assertEqual(sum(e["type"] == "started" for e in events), 1)

    def test_identical_start_redelivery_across_rpc_and_settlement_orders_counts_once(self):
        for early in (False, True):
            for idle_first in (False, True):
                with self.subTest(early=early, idle_first=idle_first):
                    self.run_duplicate(early, idle_first)

    def test_conflicting_native_ids_settings_and_reroutes_still_hold(self):
        changes = [lambda f: f["params"]["turn"].update(model="wrong-model"),
                   lambda f: f["params"]["turn"].update(effort="low"),
                   lambda f: f["params"]["turn"].update(id="foreign-turn"),
                   lambda f: f["params"].update(threadId="foreign-thread"),
                   lambda f: f.update(method="model/rerouted")]
        for early in (False, True):
            for n, changed in enumerate(changes):
                with self.subTest(early=early, conflict=n):
                    self.run_duplicate(early, False, changed)

    def test_available_native_settings_survive_identical_redelivery(self):
        for early in (False, True):
            with self.subTest(early=early):
                self.run_duplicate(early, False, reported=True)
