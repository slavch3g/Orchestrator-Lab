"""Independent source mutations for the three scoped REV findings."""

from copy import deepcopy
from hashlib import sha256
import json
import unittest

from support import assess, evidence, pages, qa_evidence
from s0_handoff import assess_handoff
import test_runtime


class ReceiptEdgeChecks(unittest.TestCase):
    def test_matching_and_permitted_absent_versions_on_both_edges(self):
        for contested in (False, True):
            for index in (0, 1):
                for supplied in (False, True):
                    record = evidence(contested)
                    receipt = record["handoffs"][index]["receipt"]
                    if supplied:
                        receipt["version"] = record["handoffs"][index]["claim"]["version"]
                    else:
                        receipt.pop("version", None)
                    with self.subTest(contested=contested, edge=index, supplied=supplied):
                        self.assertEqual(assess(record)["verdict"], "PASS")

    def test_conflicting_or_malformed_versions_on_both_edges(self):
        for contested in (False, True):
            for index in (0, 1):
                version = evidence(contested)["handoffs"][index]["claim"]["version"]
                for supplied in (version + 1, str(version), float(version), True, False, None, []):
                    record = evidence(contested)
                    record["handoffs"][index]["receipt"]["version"] = supplied
                    with self.subTest(contested=contested, edge=index, supplied=supplied):
                        self.assertEqual(assess(record)["verdict"], "HOLD")


class ReportedSettingsChecks(unittest.TestCase):
    def test_matching_or_unknown_native_settings_preserve_the_waiver(self):
        for contested in (False, True):
            for n in range(3):
                for supplied in (None, "matching"):
                    record = evidence(contested)
                    assignment = record["assignments"][n]
                    start = next(e for e in record["events"] if e["type"] == "started"
                                 and e["assignment"] == assignment["assignment"])
                    start["payload"].update(model=assignment["requested_model"] if supplied else None,
                        effort=assignment["requested_effort"] if supplied else None,
                        reasoningEffort=assignment["requested_effort"] if supplied else None)
                    self.assertEqual(assess(record)["verdict"], "PASS")

    def test_each_reported_native_discrepancy_holds_in_both_cases(self):
        for contested in (False, True):
            for n in range(3):
                for kind in ("started", "terminal", "idle", "dispatch"):
                    for field, value in (("model", "synthetic-unsupported-model"),
                                         ("effort", "low"), ("reasoningEffort", "low")):
                        record = evidence(contested)
                        a = record["assignments"][n]
                        event = next(e for e in record["events"] if e["type"] == kind and e["assignment"] == a["assignment"])
                        event["payload"][field] = value
                        with self.subTest(contested=contested, assignment=n, kind=kind, field=field):
                            self.assertEqual(assess(record)["verdict"], "HOLD")

    def test_matching_summary_does_not_hide_a_native_conflict_or_alias(self):
        for contested in (False, True):
            record = evidence(contested)
            a = record["assignments"][2]
            a.update(reported_model=a["requested_model"], reported_effort=a["requested_effort"])
            start = next(e for e in record["events"] if e["type"] == "started" and e["assignment"] == a["assignment"])
            start["payload"].update(effort=a["requested_effort"], reasoningEffort="low")
            self.assertEqual(assess(record)["verdict"], "HOLD")
            for field, value in (("model", "synthetic-unsupported-model"),
                                 ("effort", "low"), ("reasoningEffort", "low")):
                record = evidence(contested)
                inventory, history = pages()
                history[("after", "synthetic-q", "last")]["turns"][0][field] = value
                self.assertEqual(assess_handoff(record, lambda phase, cursor: inventory[(phase, cursor)],
                    lambda phase, thread, cursor: history[(phase, thread, cursor)])["verdict"], "HOLD")


class ExecutionSourceChecks(unittest.TestCase):
    def test_separate_positive_request_source_passes_clean_and_contested(self):
        for contested in (False, True):
            result = assess(evidence(contested))
            self.assertEqual((result["verdict"], result["starts"], result["qa_resumes"]), ("PASS", 3, 1))

    def test_unextended_qa_positive_source_is_correctly_held(self):
        for contested in (False, True):
            self.assertEqual(assess(qa_evidence(contested))["verdict"], "HOLD")

    def test_missing_request_or_persisted_intent_digest_cannot_pass(self):
        for contested in (False, True):
            for missing in ("request", "intent_digest"):
                record = evidence(contested)
                if missing == "request":
                    record["events"] = [e for e in record["events"] if e["type"] != "request"]
                else:
                    del record["handoffs"][1]["intent"]["digest"]
                self.assertEqual(assess(record)["verdict"], "HOLD")

    def test_losing_request_reference_does_not_reach_winning_a3(self):
        for field in ("winner", "digest"):
            record = evidence(True)
            loser = record["race"]["submissions"][1]
            request = next(e for e in record["events"] if e["type"] == "request")
            request["payload"][field] = loser["comment"]["id"] if field == "winner" else loser["digest"]
            self.assertEqual(assess(record)["verdict"], "HOLD")

    def test_reported_dispatch_or_native_reference_conflicts_hold(self):
        for kind in ("intent_committed", "dispatch", "started"):
            for field in ("intent", "winner", "digest"):
                record = evidence(True)
                event = next(e for e in record["events"] if e["type"] == kind and e["assignment"] == "synthetic-a3")
                event["payload"][field] = "synthetic-conflicting-reference"
                self.assertEqual(assess(record)["verdict"], "HOLD")
        for field in ("intent", "winner", "digest"):
            inventory, history = pages()
            history[("after", "synthetic-q", "last")]["turns"][0][field] = "synthetic-conflicting-reference"
            self.assertEqual(assess_handoff(evidence(True), lambda phase, cursor: inventory[(phase, cursor)],
                lambda phase, thread, cursor: history[(phase, thread, cursor)])["verdict"], "HOLD")

    def test_changed_intent_summary_with_unchanged_request_holds(self):
        record = evidence(True)
        for intent_source in (record["handoffs"][1]["intent"], record["race"]["durable_intents"][0]):
            intent_source["id"] = "synthetic-unrelated-intent"
        self.assertEqual(assess(record)["verdict"], "HOLD")

    def test_request_must_match_native_pair_explicit_settings_and_window(self):
        for field, value in (("turn", "synthetic-other-turn"), ("thread", "synthetic-other-thread"),
                             ("assignment", "synthetic-other-assignment"), ("attempt", "synthetic-other-attempt")):
            record = evidence(True)
            request = next(e for e in record["events"] if e["type"] == "request")
            request[field] = value
            self.assertEqual(assess(record)["verdict"], "HOLD")
        for field, value in (("requested_model", "synthetic-unsupported-model"), ("requested_effort", "low"),
                             ("request_thread", "synthetic-other-thread"), ("method", "thread/resume"),
                             ("requested_at", 140), ("request_digest", None),
                             ("comment_url", "https://linear.app/synthetic/issue/other#comment-loser")):
            record = evidence(True)
            next(e for e in record["events"] if e["type"] == "request")["payload"][field] = value
            self.assertEqual(assess(record)["verdict"], "HOLD")

    def test_second_request_for_the_same_a3_is_inconsistent_activity(self):
        record = evidence(True)
        request = deepcopy(next(e for e in record["events"] if e["type"] == "request"))
        request["id"] = "synthetic-second-request"
        record["events"].append(request)
        self.assertEqual(assess(record)["verdict"], "HOLD")

    def test_real_runtime_boundary_records_actual_wire_and_native_response(self):
        rpc, events = test_runtime.RPC(early=True, idle_first=True), []
        actor = test_runtime.RuntimeChecks.actor(self, rpc, events)
        for n in range(3):
            actor(test_runtime.intent(n))
            actor.pump_until_settled()
        requests = [p for method, p in rpc.calls if method == "turn/start"]
        captured = [e for e in events if e["type"] == "request"]
        self.assertEqual(len(captured), 2)
        for event, parameters in zip(captured, requests[1:]):
            actual_reference = json.loads(parameters["input"][0]["text"].split("\nHandoff evidence: ", 1)[1])
            for key in ("intent", "winner", "digest"):
                self.assertEqual(event["payload"][key], actual_reference[key])
            serialized = json.dumps(parameters, sort_keys=True, separators=(",", ":"), allow_nan=False)
            self.assertEqual(event["payload"]["request_digest"], sha256(serialized.encode()).hexdigest())
            self.assertEqual(event["thread"], parameters["threadId"])
            native = [e for e in events if e["type"] == "started" and e["turn"] == event["turn"]]
            self.assertEqual(len(native), 1)
            self.assertNotIn("winner", native[0]["payload"], "do not invent a native field")
            self.assertNotIn("input", event["payload"])
            self.assertNotIn(parameters["input"][0]["text"], json.dumps(event))


if __name__ == "__main__":
    unittest.main()
