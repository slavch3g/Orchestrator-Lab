"""DEV-owned synthetic checks. No process, network or live probe is started."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
from io import BytesIO
from types import SimpleNamespace
import unittest

from s0_contract import (CORE_OPERATIONS, FIXTURE_BLOB, MODEL, ROLE_PAIRS, EvidenceError,
                         assess_run, capture_event, guarded_start)
from s0_client import (History, InstalledProtocol, NATIVE_REQUIRED, ProbeClient,
                       StdioRPC, WaitAction, fixture_inventory, model_page)

ROOT = Path(__file__).resolve().parents[2]


def sample():
    context = {"issue": "LLM-141", "dt": "dev-synthetic", "attempt": "dev-attempt", "session": "dev-session",
               "workflow": "s0.1", "role": "QA", "thread": "probe", "category": "Execution", "severity": "Info"}
    inventory = fixture_inventory((ROOT / "README.md").read_bytes())
    events = []
    def event(kind, turn, assignment, payload):
        n = len(events) + 1
        events.append({**context, "id": f"d{n}", "occurred_at": f"2026-01-02T00:00:{n:02d}Z",
                       "source": "runtime", "type": kind, "turn": turn, "assignment": assignment, "payload": payload})
    for turn, assignment in [("one", "first"), ("two", "second")]:
        event("started", turn, assignment, {"model": None, "effort": None, "settings_source": "runtime"})
        if turn == "two":
            event("wait_request", turn, assignment, {"marker": "dev-safe-marker", "identifier": inventory["second_identifier"], "read_only": True})
            event("interrupt_request", turn, assignment, {"active": True})
        event("terminal", turn, assignment, {"state": "completed" if turn == "one" else "interrupted"})
        if turn == "two":
            event("action_settled", turn, assignment, {"active": False})
        event("idle", turn, assignment, {"active_turn": None})
    event("closed", "two", "second", {"ownership_ended": True})
    event("released", "two", "second", {"history_retained": True})
    dispatch = [{"thread": "probe", "turn": t, "assignment": a, "model": MODEL, "effort": "high"}
                for t, a in [("one", "first"), ("two", "second")]]
    record = {"trial_threads": ["probe"], "events": events, "dispatch": dispatch,
              "inputs": [{"thread": "probe", "assignment": "first", "automatic": True,
                          "instruction": "count", "references": ["issue", "role", "fixture"], "marker": "dev-safe-marker"},
                         {"thread": "probe", "assignment": "second", "automatic": True, "instruction": "second"}],
              "reads": [{"reference": ref, "source": "tool", "read_only": True, "thread": "probe", "turn": "one", "assignment": "first"}
                        for ref in ("issue", "role", "fixture")],
              "output": {"count": 2, "thread": "probe", "turn": "one", "assignment": "first"},
              "fixture": inventory, "safe_marker": "dev-safe-marker", "usage": None, "interventions": [], "reroutes": []}
    history = [{"thread": "probe", "turn": req["turn"], "assignment": req["assignment"], "started": True,
                "terminal": "completed" if n == 0 else "interrupted", "model": None, "effort": None}
               for n, req in enumerate(dispatch)]
    pages = {("before", "probe", None): {"turns": [], "next_cursor": None},
             ("after", "probe", None): {"turns": history, "next_cursor": None}}
    return record, pages


def assess(record, pages):
    return assess_run(record, lambda phase, thread, cursor: deepcopy(pages[(phase, thread, cursor)]))


class AssessmentTests(unittest.TestCase):
    def test_both_runtime_fields_unknown_in_events_and_history(self):
        r, pages = sample()
        result = assess(r, pages)
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(result["starts"], [["probe", "one"], ["probe", "two"]])
        self.assertIsNone(result["usage"])
        self.assertTrue(all(v["model"] is None and v["effort"] is None for v in result["settings"]))

    def test_model_only_unknown(self):
        r, pages = sample()
        for e in r["events"]:
            if e["type"] == "started": e["payload"]["effort"] = "high"
        for row in pages[("after", "probe", None)]["turns"]: row["effort"] = "high"
        self.assertEqual(assess(r, pages)["verdict"], "PASS")

    def test_effort_only_unknown(self):
        r, pages = sample()
        for e in r["events"]:
            if e["type"] == "started": e["payload"]["model"] = MODEL
        for row in pages[("after", "probe", None)]["turns"]: row["model"] = MODEL
        self.assertEqual(assess(r, pages)["verdict"], "PASS")

    def test_absent_runtime_keys_are_unknown(self):
        r, pages = sample()
        for e in r["events"]:
            if e["type"] == "started": e["payload"].pop("model"); e["payload"].pop("effort")
        for row in pages[("after", "probe", None)]["turns"]: row.pop("model"); row.pop("effort")
        self.assertEqual(assess(r, pages)["verdict"], "PASS")

    def test_observed_conflicts_and_false_provenance(self):
        for field, value in [("model", "other"), ("effort", "medium"), ("settings_source", "request"), ("settings_source", "self_report")]:
            for layer in ("event", "history"):
                with self.subTest(field=field, layer=layer):
                    r, pages = sample()
                    row = r["events"][0]["payload"] if layer == "event" else pages[("after", "probe", None)]["turns"][0]
                    row[field] = value
                    self.assertEqual(assess(r, pages)["verdict"], "HOLD")

    def test_explicit_requests_remain_mandatory(self):
        for index in (0, 1):
            for key in ("model", "effort"):
                for value in (None, "wrong"):
                    with self.subTest(index=index, key=key, value=value):
                        r, pages = sample(); r["dispatch"][index][key] = value
                        self.assertEqual(assess(r, pages)["verdict"], "HOLD")

    def test_no_dispatch_does_not_hide_unexpected_history_start(self):
        r, pages = sample(); r["dispatch"] = []
        result = assess(r, pages)
        self.assertEqual(result["verdict"], "HOLD")
        self.assertIn(["probe", "two"], result["starts"])

    def test_bad_envelope_does_not_hide_later_unexpected_start(self):
        r, pages = sample()
        r["events"][0].pop("id")
        r["events"].append({"type": "started", "thread": "foreign", "turn": "unexpected"})
        result = assess(r, pages)
        self.assertEqual(result["verdict"], "HOLD")
        self.assertIn(["foreign", "unexpected"], result["starts"])

    def test_before_history_is_fully_paged(self):
        r, pages = sample()
        old = {"thread": "probe", "turn": "old", "started": True, "terminal": "completed"}
        pages[("before", "probe", None)]["next_cursor"] = "prior-page"
        pages[("before", "probe", "prior-page")] = {"turns": [old], "next_cursor": None}
        pages[("after", "probe", None)]["turns"].append(old)
        calls = []
        def read(phase, thread, cursor):
            calls.append((phase, cursor)); return deepcopy(pages[(phase, thread, cursor)])
        self.assertEqual(assess_run(r, read)["verdict"], "PASS")
        self.assertIn(("before", "prior-page"), calls)

    def test_repeated_history_cursor_holds(self):
        r, pages = sample()
        pages[("before", "probe", None)]["next_cursor"] = "loop"
        pages[("before", "probe", "loop")] = {"turns": [], "next_cursor": "loop"}
        self.assertEqual(assess(r, pages)["verdict"], "HOLD")

    def test_reroute_not_waived(self):
        r, pages = sample(); r["reroutes"] = [{"resolved_model": "other"}]
        self.assertEqual(assess(r, pages)["verdict"], "HOLD")

    def test_false_settlement_not_waived(self):
        r, pages = sample()
        next(e for e in r["events"] if e["type"] == "action_settled")["payload"]["active"] = True
        self.assertEqual(assess(r, pages)["verdict"], "HOLD")


class RecordingRPC:
    def __init__(self):
        self.calls, self.replies, self.history = [], [], []
        self.authority = None
        self.handler = lambda frame: None

    def call(self, method, params):
        self.calls.append((method, deepcopy(params)))
        if method == "model/list":
            return {"data": [{"id": MODEL, "model": MODEL, "supportedReasoningEfforts": [
                {"reasoningEffort": "high"}, {"reasoningEffort": "medium"}]}], "nextCursor": None}
        if method == "thread/start": return {"thread": {"id": "native-thread"}}
        if method == "thread/resume": return {"thread": {"id": "native-thread"}}
        if method == "turn/start":
            n = sum(m == "turn/start" for m, _ in self.calls)
            return {"turn": {"id": f"native-{n}"}}
        if method == "turn/interrupt": return {}
        if method == "thread/unsubscribe": return {"status": "unsubscribed"}
        if method == "thread/turns/list": return {"data": deepcopy(self.history), "nextCursor": None}
        raise AssertionError("Unexpected offline RPC")

    def reply(self, request_id, result): self.replies.append((request_id, deepcopy(result)))


class ClientTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        schema = Path(self.tmp.name) / "schema"; schema.mkdir()
        # Representative sanitized installed shape, not installed-runtime evidence.
        text = json.dumps({"oneOf": [{"properties": {"method": {"enum": [m]}}} for m in sorted(NATIVE_REQUIRED)]})
        (schema / "ClientRequest.json").write_text(text)
        self.protocol = InstalledProtocol(schema, "representative-offline")
        self.facts = self.protocol.facts("chatgpt")
        self.facts["ordinary_usage_allowed"] = True
        self.rpc = RecordingRPC()
        self.cwd = Path(self.tmp.name) / "probe"; self.cwd.mkdir()
        self.context = {"dt": "test-dt", "attempt": "test-attempt", "session": "probe-session", "revision": "offline-revision"}
        self.auth = {"explicit_trial": True, "issue": "LLM-141", "attempt": "test-attempt", "revision": "offline-revision",
                     "schema_sha256": self.protocol.tree_sha256, "reference": "synthetic authority only"}
        self.rpc.authority = self.auth
        self.sinks = []
        self.references = {"issue": b"Read-only assigned issue reference", "role": b"Read-only QA role reference",
                           "fixture": (ROOT / "README.md").read_bytes()}
        self.client = ProbeClient(self.rpc, self.protocol, self.facts, self.references, self.cwd, ROOT,
                                  self.context, authority=self.auth, sink=self.sinks.append)

    def start_event(self, turn):
        self.client.observe({"method": "turn/started", "params": {"threadId": "native-thread", "turn": {"id": turn}}})

    def complete(self, turn, status):
        self.client.observe({"method": "turn/completed", "params": {"threadId": "native-thread", "turn": {"id": turn, "status": status}}})

    def idle(self):
        self.client.observe({"method": "thread/status/changed", "params": {"threadId": "native-thread", "status": {"type": "idle"}}})

    def first(self):
        self.client.create(); self.client.activate("assignment-one"); self.start_event("native-1")
        for n, ref in enumerate(("issue", "role", "fixture")):
            self.client.observe({"id": f"read-{n}", "method": "item/tool/call", "params": {
                "threadId": "native-thread", "turnId": "native-1", "callId": f"call-{n}", "tool": "read_reference",
                "arguments": {"reference": ref}}})
        self.client.observe({"method": "item/completed", "params": {"threadId": "native-thread", "turnId": "native-1",
                             "item": {"type": "agentMessage", "id": "count", "text": '{"count":2}'}}})
        self.complete("native-1", "completed"); self.idle()
        # Independently supplied server history after the real first turn.
        self.rpc.history = [{"id": "native-1", "startedAt": 100, "status": "completed"}]

    def second(self):
        self.client.activate("assignment-two", resume=True); self.start_event("native-2")
        self.client.observe({"id": "wait-rpc", "method": "item/tool/call", "params": {
            "threadId": "native-thread", "turnId": "native-2", "callId": "wait-call", "tool": "wait_action",
            "arguments": {"marker": self.client.record["safe_marker"], "identifier": self.client.record["fixture"]["second_identifier"]}}})

    def test_full_native_mapping_unknowns_history_and_explicit_transport(self):
        self.first(); self.second(); self.client.interrupt()
        self.complete("native-2", "interrupted")
        self.client.observe({"method": "item/completed", "params": {"threadId": "native-thread", "turnId": "native-2",
            "item": {"type": "dynamicToolCall", "id": "wait-call", "tool": "wait_action", "status": "failed"}}})
        self.idle()
        self.rpc.history = [{"id": "native-1", "startedAt": 100, "status": "completed"},
                            {"id": "native-2", "startedAt": 200, "status": "interrupted"}]
        self.client.release()
        result = self.client.assess()
        self.assertEqual(result["verdict"], "PASS")
        outgoing = [p for m, p in self.rpc.calls if m == "turn/start"]
        self.assertEqual(len(outgoing), 2)
        self.assertTrue(all(p["model"] == MODEL and p["effort"] == "high" for p in outgoing))
        self.assertTrue(all(v["model"] is None and v["effort"] is None for v in result["settings"]))
        self.assertFalse(self.client.ownership)

    def test_resume_never_reinjects_marker_or_oracle_or_recreated_history(self):
        self.first(); self.second()
        marker, oracle = self.client.record["safe_marker"], self.client.record["fixture"]["second_identifier"]
        resume_calls = self.rpc.calls[next(i for i, (m, _) in enumerate(self.rpc.calls) if m == "thread/resume"):]
        self.assertNotIn(marker, json.dumps(resume_calls)); self.assertNotIn(oracle, json.dumps(resume_calls))
        self.assertNotIn('"history"', json.dumps(resume_calls)); self.assertNotIn('"baseInstructions"', json.dumps(resume_calls))

    def test_interrupt_ack_cannot_establish_settlement(self):
        self.first(); self.second(); self.client.interrupt()
        self.assertEqual(self.client.active, "native-2"); self.assertFalse(self.client.wait.settled)
        with self.assertRaises(EvidenceError): self.client.release()
        self.assertFalse(any(m == "thread/unsubscribe" for m, _ in self.rpc.calls))

    def test_unexpected_actual_start_without_request_is_preserved(self):
        self.client.create(); self.start_event("surprise")
        self.assertEqual(self.client.record["events"][0]["type"], "started")
        self.assertEqual(self.client.record["dispatch"], [])
        r = self.client.record
        result = assess_run(r, lambda phase, thread, cursor: {"turns": [], "next_cursor": None})
        self.assertEqual(result["verdict"], "HOLD"); self.assertIn(["native-thread", "surprise"], result["starts"])

    def test_unsupported_pair_sends_no_turn_request(self):
        self.client.create(); self.facts["account_mode"] = "api"
        with self.assertRaises(EvidenceError): self.client.activate("one")
        self.assertFalse(any(m == "turn/start" for m, _ in self.rpc.calls))

    def test_no_trial_authority(self):
        with self.assertRaises(EvidenceError):
            ProbeClient(self.rpc, self.protocol, self.facts, self.references, self.cwd, ROOT, self.context)

    def test_native_history_is_not_dispatch_generated(self):
        self.rpc.history = [{"id": "unrequested", "status": "completed", "startedAt": 123}]
        history = History(self.rpc); rows = history.snapshot("after", "a-thread")
        self.assertEqual(rows[0]["turn"], "unrequested"); self.assertIsNone(rows[0]["model"])
        self.assertIsNone(rows[0]["effort"]); self.assertIsNone(rows[0]["assignment"])

    def test_reported_thread_mismatch_holds_without_runtime_attribution(self):
        self.client.create()
        with self.assertRaises(EvidenceError):
            self.client.observe({"method": "thread/settings/updated", "params": {
                "threadId": "native-thread", "threadSettings": {"model": "other", "effort": "high"}}})
        self.assertTrue(self.client.halted)
        self.assertEqual(self.client.record["thread_settings"][-1]["source"], "thread_configuration")

    def test_thread_settings_do_not_fill_runtime_unknowns(self):
        self.client.create(); self.client.activate("first"); self.start_event("native-1")
        self.client.observe({"method": "thread/settings/updated", "params": {
            "threadId": "native-thread", "threadSettings": {"model": MODEL, "effort": "high"}}})
        started = next(e for e in self.client.record["events"] if e["type"] == "started")
        self.assertIsNone(started["payload"]["model"]); self.assertIsNone(started["payload"]["effort"])

    def test_normal_and_exceptional_sinks_redacted(self):
        self.first()
        secret = "sk-dev-canary-12345678901234567890"
        for kind in ("output", "error"):
            self.client.emit(kind, {"message": "SAFE-MARKER " + secret, "raw_prompt": "private-prompt",
                                    "private_path": "/Users/synthetic/private"})
        encoded = json.dumps(self.sinks)
        self.assertNotIn(secret, encoded); self.assertNotIn("private-prompt", encoded)
        self.assertNotIn("/Users/synthetic/private", encoded); self.assertIn("SAFE-MARKER", encoded)
        self.assertNotIn('"count":2', encoded)  # raw agent output not exported


class BoundaryTests(unittest.TestCase):
    def test_later_catalog_contradiction_refuses_before_dispatch(self):
        text = json.dumps({"example": "offline only"})
        facts = {"version": "offline", "schema": text, "schema_sha256": sha256(text.encode()).hexdigest(),
                 "operations": list(CORE_OPERATIONS), "account_mode": "chatgpt"}
        request = {"role": "QA", "model": MODEL, "effort": "high", "thread": "offline", "assignment": "a"}
        pages = {None: {"models": [{"id": MODEL, "efforts": ["medium", "high"]}], "next_cursor": "later"},
                 "later": {"models": [{"id": MODEL, "efforts": ["low"]}], "next_cursor": None}}
        sent = []; self.assertFalse(guarded_start(facts, pages.__getitem__, ROLE_PAIRS, request, sent.append))
        self.assertEqual(sent, [])

    def test_missing_release_rejected_by_native_preflight(self):
        with tempfile.TemporaryDirectory() as directory:
            text = json.dumps({"oneOf": [{"properties": {"method": {"enum": [m]}}} for m in sorted(CORE_OPERATIONS)]})
            (Path(directory) / "ClientRequest.json").write_text(text)
            with self.assertRaises(EvidenceError): InstalledProtocol(directory, "offline")

    def test_catalog_mapping_requires_explicit_efforts(self):
        rpc = RecordingRPC()
        page = model_page(rpc, None)
        self.assertEqual(page["models"], [{"id": MODEL, "efforts": ["high", "medium"]}])

    def test_sink_error_contains_no_original_or_echoed_canary(self):
        secret = "sk-ephemeral-synthetic-secret-1234567890"; calls = []
        def sink(value): calls.append(value); raise OSError(secret)
        with self.assertRaises(OSError) as exc: capture_event({"message": "safe " + secret}, sink)
        self.assertNotIn(secret, str(exc.exception)); self.assertEqual(len(calls), 1)
        self.assertNotIn(secret, json.dumps(calls)); self.assertIn("safe", json.dumps(calls))

    def test_wait_response_is_not_runtime_settlement(self):
        wait = WaitAction(); wait.begin({"params": {"callId": "a", "arguments": {}}})
        self.assertFalse(wait.settled)
        with self.assertRaises(EvidenceError): wait.observe_completed("other", "completed")
        self.assertFalse(wait.settled)

    def test_usage_counters_survive_secret_redaction(self):
        out = []
        capture_event({"usage": {"input_tokens": 9, "outputTokens": 3, "token": "sk-test-secret"}}, out.append)
        self.assertEqual(out[0]["usage"]["input_tokens"], 9)
        self.assertEqual(out[0]["usage"]["outputTokens"], 3)
        self.assertEqual(out[0]["usage"]["token"], "[redacted]")

    def test_stdio_wire_and_metadata_mode_without_process(self):
        rpc = StdioRPC.__new__(StdioRPC)
        rpc.authority, rpc.sequence, rpc.held = None, 0, False
        rpc.process = SimpleNamespace(stdin=BytesIO())
        values = []; rpc.sink = values.append
        rpc.handler = lambda frame: None
        rpc.receive = lambda: {"id": 1, "result": {"data": [], "nextCursor": None}}
        rpc.call("model/list", {"cursor": None})
        wire = rpc.process.stdin.getvalue()
        self.assertEqual(json.loads(wire), {"id": 1, "method": "model/list", "params": {"cursor": None}})
        with self.assertRaises(EvidenceError): rpc.call("turn/start", {"threadId": "forbidden"})
        self.assertEqual(rpc.process.stdin.getvalue(), wire)

    def test_stdio_exception_sink_has_no_raw_prompt_or_canary(self):
        rpc = StdioRPC.__new__(StdioRPC)
        rpc.authority, rpc.sequence, rpc.held = {"synthetic": True}, 0, False
        class BadWriter:
            def write(self, value): raise OSError("sk-synthetic-wire-secret-123456789")
        rpc.process = SimpleNamespace(stdin=BadWriter())
        out = []; rpc.sink = out.append
        with self.assertRaises(EvidenceError):
            rpc.call("turn/start", {"input": [{"text": "private-prompt sk-synthetic-wire-secret-123456789"}]})
        self.assertNotIn("sk-synthetic", json.dumps(out)); self.assertNotIn("private-prompt", json.dumps(out))
        self.assertTrue(rpc.held)


if __name__ == "__main__":
    unittest.main()
