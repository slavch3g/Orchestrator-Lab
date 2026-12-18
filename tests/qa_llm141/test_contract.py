"""Independent candidate checks; import failure is a missing implementation, never a pass."""

from hashlib import sha1
import importlib
import json
from pathlib import Path
import unittest

from fixtures import (CANARY, CATALOG, FACTS, MODEL, PAIRS, REQUEST, SAFE,
                      clone, event, history_pages, record)


class FixtureChecks(unittest.TestCase):
    def test_pinned_readonly_inventory(self):
        data = (Path(__file__).resolve().parents[2] / "README.md").read_bytes()
        blob = sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        self.assertEqual(blob, "b99da8c523aecabdee6d5f050d5c31c98286cea0")
        rows = [line.split("|")[1:3] for line in data.decode().splitlines() if line.startswith("|")][2:]
        self.assertEqual([(a.strip(), int(b)) for a, b in rows],
                         [("Amber tile", 3), ("Cobalt spool", 7)])
        self.assertEqual(len(rows), 2)

    def test_synthetic_oracle_consistency(self):
        r = record()
        self.assertEqual([e["payload"]["state"] for e in r["events"] if e["type"] == "terminal"],
                         ["completed", "interrupted"])
        self.assertEqual(len({(e["thread"], e["turn"]) for e in r["events"] if e["type"] == "started"}), 2)
        self.assertNotIn("marker", r["inputs"][1])
        self.assertEqual(r["events"][4]["payload"]["identifier"], "Cobalt spool")
        self.assertIsNone(r["usage"])


class CandidateChecks(unittest.TestCase):
    def setUp(self):
        # DEV supplies this module in production-owned files. No fallback or test adapter.
        self.candidate = importlib.import_module("s0_contract")

    def guard(self, facts=None, catalog=None, pairs=None, request=None):
        pages = clone(CATALOG if catalog is None else catalog)
        calls, sent, turns = [], [], []

        def read_models(cursor):
            calls.append(cursor)
            if len(calls) > 8:
                raise AssertionError("catalog cursor loop was not refused")
            return clone(pages[cursor])

        def dispatch(value):
            sent.append(clone(value))
            turns.append((value["thread"], "synthetic-start"))

        result = self.candidate.guarded_start(clone(FACTS if facts is None else facts),
                                              read_models, clone(PAIRS if pairs is None else pairs),
                                              clone(REQUEST if request is None else request), dispatch)
        return result, calls, sent, turns

    def refused(self, **kwargs):
        result, _, sent, turns = self.guard(**kwargs)
        self.assertIs(result, False)
        self.assertEqual(sent, [], "unsupported configuration dispatched a start request")
        self.assertEqual(turns, [], "unsupported configuration produced a synthetic actual start")

    def assess(self, r=None, pages=None):
        r = record() if r is None else r
        pages = history_pages() if pages is None else pages
        calls = []

        def read_history(phase, thread, cursor):
            calls.append((phase, thread, cursor))
            if len(calls) > 16:
                raise AssertionError("history pagination did not terminate")
            key = (phase, thread, cursor)
            if key in pages:
                return clone(pages[key])
            if thread == "trial-q":
                return clone(pages[(phase, cursor)])
            return {"turns": [], "next_cursor": None}

        result = self.candidate.assess_run(clone(r), read_history)
        self.assertIn(result["verdict"], ("PASS", "HOLD", "INCONCLUSIVE"))
        return result, calls

    def held(self, r=None, pages=None):
        result, _ = self.assess(r, pages)
        self.assertEqual(result["verdict"], "HOLD")

    def test_141_1_pages_all_models_before_one_explicit_start(self):
        result, calls, sent, turns = self.guard()
        self.assertIs(result, True)
        self.assertEqual(calls, [None, "p2"])
        self.assertEqual(sent, [REQUEST])
        self.assertEqual(len(turns), 1)

    def test_141_1_unsupported_role_pairs_zero_requests_and_turns(self):
        for role in PAIRS:
            with self.subTest(role=role):
                pairs = clone(PAIRS)
                pairs[role] = [MODEL, "unsupported"]
                self.refused(pairs=pairs)
                pairs = clone(PAIRS)
                del pairs[role]
                self.refused(pairs=pairs)

    def test_141_1_missing_settings_and_substitution_are_refused(self):
        for key in ("model", "effort", "role", "thread", "assignment"):
            with self.subTest(missing=key):
                req = clone(REQUEST)
                del req[key]
                self.refused(request=req)
        for key, value in (("model", "decoy"), ("effort", "medium"), ("role", "LOG")):
            with self.subTest(changed=key):
                self.refused(request={**REQUEST, key: value})

    def test_141_1_missing_capability_or_bad_schema_is_refused(self):
        for key in FACTS:
            with self.subTest(missing=key):
                facts = clone(FACTS)
                del facts[key]
                self.refused(facts=facts)
        self.refused(facts={**FACTS, "schema_sha256": "0" * 64})
        self.refused(facts={**FACTS, "account_mode": "api"})
        for operation in FACTS["operations"]:
            with self.subTest(operation=operation):
                self.refused(facts={**FACTS, "operations": [v for v in FACTS["operations"] if v != operation]})

    def test_141_1_incomplete_or_looping_catalog_is_refused(self):
        for pages in ({None: {"models": [], "next_cursor": None}},
                      {None: {"models": [], "next_cursor": "p2"},
                       "p2": {"models": [], "next_cursor": "p2"}},
                      {None: {"models": [{"id": MODEL}], "next_cursor": None}}):
            with self.subTest(pages=pages):
                self.refused(catalog=pages)

    def test_141_2_3_4_complete_observations_and_independent_paged_history(self):
        result, calls = self.assess()
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(sorted(map(tuple, result["starts"])), [("trial-q", "t1"), ("trial-q", "t2")])
        self.assertIsNone(result["usage"], "unknown usage became zero")
        self.assertEqual(calls, [("before", "trial-q", None),
                                 ("after", "trial-q", None), ("after", "trial-q", "last")])

    def test_141_2_read_evidence_and_count_are_required(self):
        for reference in ("issue", "role", "fixture"):
            with self.subTest(reference=reference):
                r = record()
                r["reads"] = [v for v in r["reads"] if v["reference"] != reference]
                self.held(r)
        for count in (None, 0, 1, 3, "2"):
            with self.subTest(count=count):
                r = record()
                r["output"]["count"] = count
                self.held(r)
        r = record()
        r["reads"][0]["source"] = "self_report"
        self.held(r)
        r = record()
        r["reads"][0]["read_only"] = False
        self.held(r)

    def test_141_2_automatic_references_marker_and_completion_required(self):
        for key, value in (("automatic", False), ("references", []), ("marker", "")):
            with self.subTest(field=key):
                r = record()
                r["inputs"][0][key] = value
                self.held(r)
        for kind in ("started", "terminal", "idle"):
            with self.subTest(missing=kind):
                r = record()
                r["events"] = [e for e in r["events"] if not (e["turn"] == "t1" and e["type"] == kind)]
                self.held(r)

    def test_141_3_resume_requires_delta_fresh_assignment_and_same_thread(self):
        for change in ("assignment", "thread", "marker", "instruction"):
            with self.subTest(change=change):
                r = record()
                r["inputs"][1][change] = {"assignment": "a1", "thread": "other",
                                           "marker": SAFE, "instruction": "count items"}[change]
                self.held(r)

    def test_141_3_marker_and_second_identifier_in_observed_wait(self):
        for key, value in (("marker", "wrong"), ("identifier", "Amber tile"), ("read_only", False)):
            with self.subTest(change=key):
                r = record()
                r["events"][4]["payload"][key] = value
                self.held(r)
        r = record()
        r["events"][4]["source"] = "self_report"
        self.held(r)

    def test_141_3_acknowledgement_unsettled_action_and_false_stop(self):
        for kind in ("started", "wait_request", "interrupt_request", "terminal", "action_settled", "idle", "closed", "released"):
            with self.subTest(missing=kind):
                r = record()
                r["events"] = [e for e in r["events"] if not (e["turn"] == "t2" and e["type"] == kind)]
                self.held(r)
        for index, key, value in ((5, "active", False), (7, "active", True),
                                  (8, "active_turn", "t2"), (9, "ownership_ended", False),
                                  (10, "history_retained", False)):
            with self.subTest(index=index):
                r = record()
                r["events"][index]["payload"][key] = value
                self.held(r)

    def test_141_3_natural_completion_is_inconclusive(self):
        r, pages = record(), history_pages()
        r["events"][6]["payload"]["state"] = "completed"
        r["events"][5]["payload"]["active"] = False
        r["events"][6]["occurred_at"] = "2026-01-01T00:00:06Z"
        r["events"][5]["occurred_at"] = "2026-01-01T00:00:07Z"
        r["events"][5], r["events"][6] = r["events"][6], r["events"][5]
        pages[("after", "last")]["turns"][0]["terminal"] = "completed"
        result, _ = self.assess(r, pages)
        self.assertEqual(result["verdict"], "INCONCLUSIVE")

    def test_141_3_stop_ordering_is_not_a_bag_of_acknowledgements(self):
        for left, right in ((4, 5), (5, 6), (7, 9), (8, 10)):
            with self.subTest(order=(left, right)):
                r = record()
                a, b = r["events"][left], r["events"][right]
                a["occurred_at"], b["occurred_at"] = b["occurred_at"], a["occurred_at"]
                self.held(r)

    def test_141_4_duplicate_notifications_do_not_hide_extra_starts(self):
        r = record()
        r["events"].insert(1, clone(r["events"][0]))
        r["events"].insert(2, {**clone(r["events"][0]), "id": "delivery-copy"})
        result, _ = self.assess(r)
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(len(result["starts"]), 2)
        r["events"].append(event(12, "started", "extra", "a2", model=MODEL, effort="high", settings_source="runtime"))
        self.held(r)

    def test_141_4_history_before_after_delta_counts_unique_pairs(self):
        r, pages = record(), history_pages()
        old = {"thread": "trial-q", "turn": "old", "assignment": "prior", "started": True,
               "terminal": "completed", "model": MODEL, "effort": "high"}
        pages[("before", None)]["turns"] = [old]
        pages[("after", None)]["turns"].append(clone(old))
        pages[("after", "last")]["turns"].append(clone(pages[("after", None)]["turns"][0]))
        result, _ = self.assess(r, pages)
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(len(result["starts"]), 2)

    def test_141_4_extra_history_start_even_on_another_thread_is_a_hold(self):
        for thread in ("trial-q", "other-trial"):
            with self.subTest(thread=thread):
                r, pages = record(), history_pages()
                r["trial_threads"] = list(dict.fromkeys(["trial-q", thread]))
                extra = clone(pages[("after", "last")]["turns"][0])
                extra.update(thread=thread, turn="extra")
                if thread == "trial-q":
                    pages[("after", "last")]["turns"].append(extra)
                else:
                    pages[("after", thread, None)] = {"turns": [extra], "next_cursor": None}
                self.held(r, pages)

    def test_141_4_every_trial_thread_gets_before_and_after_history(self):
        r = record()
        r["trial_threads"].append("empty-trial")
        result, calls = self.assess(r)
        self.assertEqual(result["verdict"], "PASS")
        self.assertIn(("before", "empty-trial", None), calls)
        self.assertIn(("after", "empty-trial", None), calls)

    def test_141_4_missing_contradictory_or_looping_history(self):
        for change in ("missing", "terminal", "model", "effort", "started", "loop"):
            with self.subTest(change=change):
                pages = history_pages()
                tail = pages[("after", "last")]
                if change == "missing":
                    tail["turns"] = []
                elif change == "loop":
                    tail["next_cursor"] = "last"
                elif change == "started":
                    tail["turns"][0]["started"] = False
                else:
                    tail["turns"][0][change] = "contradiction"
                self.held(pages=pages)

    def test_141_4_unknown_runtime_settings_are_nonblocking_and_not_inferred(self):
        # Founder waiver 9566268f: missing runtime telemetry is unknown, even
        # when the request or the other observation source reports a value.
        for layers in (("event",), ("history",), ("event", "history")):
            for turns in (("t1",), ("t2",), ("t1", "t2")):
                for fields in (("model",), ("effort",), ("model", "effort")):
                    for omit in (False, True):
                        with self.subTest(layers=layers, turns=turns, fields=fields, absent=omit):
                            r, pages = record(), history_pages()
                            for turn, index, cursor in (("t1", 0, None), ("t2", 3, "last")):
                                if turn not in turns:
                                    continue
                                rows = {"event": r["events"][index]["payload"],
                                        "history": pages[("after", cursor)]["turns"][0]}
                                for layer in layers:
                                    for field in fields:
                                        if omit:
                                            del rows[layer][field]
                                        else:
                                            rows[layer][field] = None
                            result, _ = self.assess(r, pages)
                            self.assertEqual(result["verdict"], "PASS")
                            self.assertEqual(sorted(map(tuple, result["starts"])),
                                             [("trial-q", "t1"), ("trial-q", "t2")])
                            self.assertIsNone(result["usage"])
                            expected = {
                                ("trial-q", turn, layer): {
                                    field: None if turn in turns and layer in layers and field in fields else value
                                    for field, value in (("model", MODEL), ("effort", "high"))}
                                for turn in ("t1", "t2") for layer in ("event", "history")}
                            observations = result["settings"]
                            self.assertEqual(len(observations), 4)
                            self.assertEqual({(v["thread"], v["turn"], v["source"]):
                                              {field: v[field] for field in ("model", "effort")}
                                              for v in observations}, expected)

    def test_141_4_reported_mismatch_false_provenance_and_reroute_hold(self):
        for key, value in (("model", "substitute"), ("effort", "medium"), ("settings_source", "request"),
                           ("settings_source", "self_report")):
            for turn, index, cursor in (("t1", 0, None), ("t2", 3, "last")):
                for layer in ("event", "history"):
                    for companion_unknown in (False, True):
                        with self.subTest(key=key, turn=turn, layer=layer, unknown=companion_unknown):
                            r, pages = record(), history_pages()
                            row = (r["events"][index]["payload"] if layer == "event"
                                   else pages[("after", cursor)]["turns"][0])
                            if companion_unknown:
                                row["effort" if key == "model" else "model"] = None
                            row[key] = value
                            self.held(r, pages)
        r = record()
        r["reroutes"] = [{"thread": "trial-q", "turn": "t2", "resolved_model": "substitute"}]
        self.held(r)

    def test_141_4_explicit_requests_remain_required_when_runtime_unknown(self):
        for index in (0, 1):
            for field in ("model", "effort"):
                for change in ("absent", "null", "mismatch"):
                    with self.subTest(index=index, field=field, change=change):
                        r, pages = record(), history_pages()
                        for event in r["events"]:
                            if event["type"] == "started":
                                event["payload"].update(model=None, effort=None)
                        for cursor in (None, "last"):
                            pages[("after", cursor)]["turns"][0].update(model=None, effort=None)
                        if change == "absent":
                            del r["dispatch"][index][field]
                        else:
                            r["dispatch"][index][field] = None if change == "null" else "wrong"
                        self.held(r, pages)

    def test_141_4_event_envelope_schema_and_correlation_required(self):
        for key in ("id", "occurred_at", "source", "severity", "type", "category", "issue", "dt", "attempt",
                    "session", "workflow", "role", "thread", "turn", "assignment", "payload"):
            with self.subTest(missing=key):
                r = record()
                del r["events"][0][key]
                self.held(r)
        for key, value in (("occurred_at", "yesterday"), ("severity", "made-up"),
                           ("payload", []), ("type", "unknown"), ("category", "unknown"), ("thread", "other"),
                           ("assignment", "stale"), ("issue", "LLM-144"),
                           ("dt", "other"), ("attempt", "other"), ("session", "other"), ("workflow", "s9")):
            with self.subTest(changed=key):
                r = record()
                r["events"][0][key] = value
                self.held(r)

    def test_141_4_trace_mismatch_and_conflicting_duplicate_ids(self):
        for change in ("missing", "extra", "wrong_assignment", "wrong_thread", "model", "effort", "duplicate_request"):
            with self.subTest(change=change):
                r = record()
                if change == "missing": r["dispatch"].pop()
                elif change in ("extra", "duplicate_request"):
                    extra = clone(r["dispatch"][1])
                    if change == "extra": extra["turn"] = "extra"
                    r["dispatch"].append(extra)
                else:
                    key = {"wrong_assignment": "assignment", "wrong_thread": "thread"}.get(change, change)
                    r["dispatch"][1][key] = "wrong"
                self.held(r)
        r = record()
        bad = clone(r["events"][0])
        bad["payload"]["effort"] = "medium"
        r["events"].append(bad)
        self.held(r)

    def test_141_4_manual_intervention_invalidates_demonstration(self):
        r = record()
        r["interventions"] = ["operator supplied resume marker inside measured window"]
        self.held(r)

    def test_141_4_redaction_happens_before_each_sink_including_error_events(self):
        for kind in ("output", "error"):
            for secret in (CANARY, "Bearer " + CANARY):
                with self.subTest(kind=kind, secret_form=secret[:6]):
                    original = event(12, kind, "t2", "a2", message=f"{SAFE} {secret}",
                                     nested=[{"token": secret}], raw_prompt="PRIVATE-PROMPT-141",
                                     private_reasoning="PRIVATE-REASONING-141",
                                     private_path="/Users/synthetic/private-141")
                    calls = []

                    def sink(value):
                        encoded = json.dumps(value, sort_keys=True)
                        for forbidden in (CANARY, "PRIVATE-PROMPT-141", "PRIVATE-REASONING-141", "/Users/synthetic/private-141"):
                            self.assertNotIn(forbidden, encoded, "sensitive data reached persistence/export boundary")
                        self.assertIn(SAFE, encoded)
                        self.assertEqual(value["thread"], "trial-q")
                        calls.append(clone(value))

                    self.candidate.capture_event(clone(original), sink)
                    self.assertEqual(len(calls), 1)

    def test_141_4_sink_failure_never_falls_back_to_raw_event_or_retries(self):
        calls = []

        def failing_sink(value):
            encoded = json.dumps(value)
            self.assertNotIn(CANARY, encoded)
            self.assertIn(SAFE, encoded)
            calls.append(value)
            raise OSError("synthetic persistence unavailable")

        value = event(12, "error", "t2", "a2", message=f"{SAFE} {CANARY}")
        try:
            self.candidate.capture_event(value, failing_sink)
        except OSError as exc:
            self.assertNotIn(CANARY, str(exc))
        self.assertEqual(len(calls), 1, "failed sink caused an automatic retry")


if __name__ == "__main__":
    unittest.main()
