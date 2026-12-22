"""Independent false-pass challenges; the candidate owns the evidence assessor."""

import importlib
import json
import unittest

from qa143_data import a3_execution_inputs, clone, digest, evidence, pages, NEGATIVES


class FixtureChecks(unittest.TestCase):
    def test_request_source_is_independent_of_report_and_native_history(self):
        for contested in (False, True):
            outgoing, response = a3_execution_inputs(contested)
            r = evidence(contested)
            observed = next(e for e in r["events"] if e["type"] == "request")
            self.assertEqual(observed["payload"]["request_digest"], digest(json.dumps(
                outgoing, ensure_ascii=False, sort_keys=True, separators=(",", ":"))))
            self.assertEqual(observed["turn"], response["turn"]["id"])
            before = clone(observed)
            r["handoffs"][1]["intent"]["id"] = "synthetic-substituted-intent"
            r["handoffs"][1]["comment"]["id"] = "synthetic-losing-reference"
            self.assertEqual(observed, before)
            self.assertEqual(a3_execution_inputs(contested), (outgoing, response))
            _, history = pages()
            native = history[("after", "synthetic-q", "last")]["turns"][0]
            self.assertFalse({"intent", "winner", "digest"} & set(native))

    def test_exact_unicode_bodies_have_matching_receipts_and_readbacks(self):
        for contested in (False, True):
            for h in evidence(contested)["handoffs"]:
                self.assertEqual(h["comment"], h["readback"])
                self.assertEqual(h["comment"], h["preclaim_readback"])
                self.assertEqual(digest(h["comment"]["body"]), h["registered_digest"])
                self.assertEqual(h["claim"]["digest"], h["receipt"]["digest"])

    def test_three_distinct_assignments_and_turns_reuse_only_qa_thread(self):
        a = evidence()["assignments"]
        self.assertEqual(len({x["assignment"] for x in a}), 3)
        self.assertEqual(len({x["turn"] for x in a}), 3)
        self.assertEqual(a[0]["thread"], a[2]["thread"])
        self.assertNotEqual(a[0]["thread"], a[1]["thread"])

    def test_contested_attempt_has_two_distinct_valid_overlapping_candidates(self):
        r = evidence(True)
        self.assertNotEqual(r["scope"]["attempt"], evidence()["scope"]["attempt"])
        a, b = r["race"]["submissions"]
        self.assertNotEqual(a["comment"]["id"], b["comment"]["id"])
        self.assertNotEqual(a["digest"], b["digest"])
        self.assertEqual(a["version"], b["version"])
        self.assertLess(max(a["claim_enter"], b["claim_enter"]),
                        min(a["claim_exit"], b["claim_exit"]))
        self.assertEqual(sum(x["accepted"] for x in (a, b)), 1)

    def test_loser_has_a_separate_receipt_bound_to_its_common_preclaim_state(self):
        r = evidence(True)
        winner, loser = r["race"]["submissions"]
        source = loser["receipt"]
        self.assertNotIn("receipt", winner, "preserve the winner's existing handoff source")
        self.assertNotEqual(source["id"], r["handoffs"][1]["receipt"]["id"])
        self.assertTrue(source["persisted"])
        self.assertEqual(source["comment"], loser["comment"]["id"])
        self.assertEqual(source["digest"], digest(loser["comment"]["body"]))
        self.assertEqual(source["assignment"], r["assignments"][1]["assignment"])
        self.assertEqual(source["version"], loser["version"])
        self.assertEqual(source["version"], winner["version"])

    def test_history_is_independent_paged_and_preserves_prior_turn(self):
        inv, hist = pages()
        self.assertNotIn(("before", "synthetic-q", None), hist)
        self.assertIsNone(inv[("before", "last")]["next_cursor"])
        self.assertEqual(hist[("before", "synthetic-old", None)],
                         hist[("after", "synthetic-old", None)])
        self.assertEqual(hist[("after", "synthetic-q", "last")]["turns"][0]["assignment"],
                         "synthetic-a3")

    def test_every_negative_has_observed_zero_effects(self):
        r = evidence()
        self.assertEqual(set(r["negative_windows"]), set(NEGATIVES))
        for w in r["negative_windows"].values():
            self.assertTrue(w["observed"])
            self.assertEqual((w["starts"], w["transitions"], w["counter_delta"]), (0, 0, 0))


class ExecutionBoundaryChecks(unittest.TestCase):
    def setUp(self):
        self.runtime = importlib.import_module("s0_handoff_runtime")

    def test_outgoing_capture_matches_independent_native_response_and_export(self):
        for contested in (False, True):
            outgoing, native_response = a3_execution_inputs(contested)
            captured = []

            def fake_transport(method, parameters):
                captured.append((method, clone(parameters)))
                return clone(native_response)

            returned = fake_transport("turn/start", outgoing)
            self.assertEqual(captured[0][0], "turn/start")
            proof = self.runtime.request_evidence(captured[0][1])
            observed = next(e for e in evidence(contested)["events"] if e["type"] == "request")
            self.assertEqual(proof, {k: v for k, v in observed["payload"].items() if k != "requested_at"})
            self.assertEqual(returned["turn"]["id"], observed["turn"])
            self.assertEqual(captured[0][1]["threadId"], observed["thread"])
            self.assertFalse({"intent", "winner", "digest"} & set(returned["turn"]))

    def test_request_digest_covers_actual_input_even_when_reference_is_unchanged(self):
        outgoing, _ = a3_execution_inputs()
        original = self.runtime.request_evidence(outgoing)
        outgoing["input"][0]["text"] = "Different synthetic instruction. " + outgoing["input"][0]["text"]
        changed = self.runtime.request_evidence(outgoing)
        self.assertNotEqual(original["request_digest"], changed["request_digest"])
        self.assertEqual(changed["request_digest"], digest(json.dumps(
            outgoing, ensure_ascii=False, sort_keys=True, separators=(",", ":"))))
        for key in ("intent", "winner", "digest", "comment_url"):
            self.assertEqual(original[key], changed[key])

    def test_outgoing_losing_url_cannot_match_a_winning_reference(self):
        outgoing, _ = a3_execution_inputs(True)
        outgoing["input"][0]["text"] = outgoing["input"][0]["text"].replace(
            "#comment-synthetic-comment-b", "#comment-synthetic-comment-c", 1)
        with self.assertRaises(self.runtime.Denied):
            self.runtime.request_evidence(outgoing)


class EvidenceChecks(unittest.TestCase):
    def setUp(self):
        self.candidate = importlib.import_module("s0_handoff")
        # A negative must not appear green just because its positive source is
        # incomplete. Establish both independent controls before every challenge.
        for contested in (False, True):
            self.assertEqual(self.assess(evidence(contested))[0]["verdict"], "PASS")

    def assess(self, record=None, inventory=None, history=None):
        record = evidence() if record is None else record
        default_inv, default_hist = pages()
        inventory = default_inv if inventory is None else inventory
        history = default_hist if history is None else history
        calls = []

        def read_inventory(phase, cursor):
            calls.append((phase, cursor))
            if len(calls) > 60:
                raise AssertionError("unbounded evidence traversal")
            return clone(inventory[(phase, cursor)])

        def read_history(phase, thread, cursor):
            calls.append((phase, thread, cursor))
            if len(calls) > 60:
                raise AssertionError("unbounded history traversal")
            return clone(history[(phase, thread, cursor)])

        result = self.candidate.assess_handoff(clone(record), read_inventory, read_history)
        self.assertIn(result["verdict"], ("PASS", "HOLD"))
        return result, calls

    def held(self, record=None, inventory=None, history=None):
        result, _ = self.assess(record, inventory, history)
        self.assertEqual(result["verdict"], "HOLD")

    def test_clean_run_requires_three_real_turns_and_complete_pagination(self):
        result, calls = self.assess()
        self.assertEqual((result["verdict"], result["starts"], result["qa_resumes"]), ("PASS", 3, 1))
        for key in (("before", "last"), ("after", "last"), ("after", "synthetic-q", "last")):
            self.assertIn(key, calls)
        self.assertNotIn(("before", "synthetic-q", None), calls)

    def test_contested_run_requires_one_winner_one_intent_one_a3_turn(self):
        result, _ = self.assess(evidence(True))
        self.assertEqual((result["verdict"], result["starts"]), ("PASS", 3))

    def test_winner_execution_binding_is_independent_of_submission_order(self):
        r = evidence(True)
        r["race"]["submissions"].reverse()
        result, _ = self.assess(r)
        self.assertEqual((result["verdict"], result["starts"], result["qa_resumes"]), ("PASS", 3, 1))

    def test_a3_actual_request_proof_and_each_required_field_are_mandatory(self):
        for contested in (False, True):
            r = evidence(contested)
            r["events"] = [e for e in r["events"] if e["type"] != "request"]
            self.held(r)
            original = next(e for e in evidence(contested)["events"] if e["type"] == "request")
            for field in original["payload"]:
                r = evidence(contested)
                del next(e for e in r["events"] if e["type"] == "request")["payload"][field]
                with self.subTest(contested=contested, missing=field):
                    self.held(r)

    def test_losing_reference_cannot_replace_the_actual_a3_request(self):
        for field in ("winner", "digest", "comment_url"):
            r = evidence(True)
            loser = r["race"]["submissions"][1]
            value = {"winner": loser["comment"]["id"], "digest": loser["digest"],
                     "comment_url": r["scope"]["fixture_url"] + "#comment-" + loser["comment"]["id"]}[field]
            next(e for e in r["events"] if e["type"] == "request")["payload"][field] = value
            self.held(r)

    def test_substituted_durable_intent_cannot_rewrite_the_observed_request(self):
        for contested in (False, True):
            r = evidence(contested)
            r["handoffs"][1]["intent"]["id"] = "synthetic-substituted-intent"
            if contested:
                r["race"]["durable_intents"][0]["id"] = "synthetic-substituted-intent"
            self.held(r)

    def test_extra_request_is_not_a_duplicate_notification(self):
        for contested in (False, True):
            r = evidence(contested)
            request = clone(next(e for e in r["events"] if e["type"] == "request"))
            r["events"].append(request)
            self.assertEqual(self.assess(r)[0]["verdict"], "PASS")
            request["id"] = "synthetic-extra-request"
            self.held(r)

    def test_actual_request_settings_identity_url_and_order_must_reconcile(self):
        for contested in (False, True):
            for field, value in (("requested_model", "synthetic-unsupported"),
                                 ("requested_effort", "low"), ("request_thread", "synthetic-other-q"),
                                 ("comment_url", "https://linear.app/synthetic/other#comment-synthetic-comment-b"),
                                 ("requested_at", 130), ("requested_at", 134)):
                r = evidence(contested)
                next(e for e in r["events"] if e["type"] == "request")["payload"][field] = value
                self.held(r)
            for field, value in (("assignment", "synthetic-a2"), ("thread", "synthetic-other-q"),
                                 ("turn", "synthetic-turn-2"), ("time", 134)):
                r = evidence(contested)
                next(e for e in r["events"] if e["type"] == "request")[field] = value
                self.held(r)

    def test_reported_native_event_and_history_settings_conflicts_hold(self):
        for contested in (False, True):
            for kind in ("started", "terminal"):
                for field, value in (("model", "synthetic-unsupported"), ("effort", "low"),
                                     ("reasoningEffort", "low")):
                    r = evidence(contested)
                    next(e for e in r["events"] if e["type"] == kind and
                         e["assignment"] == "synthetic-a3")["payload"][field] = value
                    self.held(r)
            _, history = pages()
            history[("after", "synthetic-q", "last")]["turns"][0]["effort"] = "low"
            self.held(evidence(contested), history=history)

    def test_supplied_receipt_version_conflicts_hold_on_both_handoffs(self):
        for contested in (False, True):
            for index in (0, 1):
                r = evidence(contested)
                r["handoffs"][index]["receipt"]["version"] = 99
                self.held(r)

    def test_losing_receipt_is_required_despite_registration_and_validity_flags(self):
        r = evidence(True)
        self.assertTrue(r["race"]["submissions"][1]["registered"])
        self.assertTrue(r["race"]["submissions"][1]["individually_valid"])
        del r["race"]["submissions"][1]["receipt"]
        self.held(r)

    def test_losing_receipt_must_match_its_comment_digest_and_a2(self):
        for field, value in (("comment", "synthetic-foreign"), ("digest", "0" * 64),
                             ("assignment", "synthetic-foreign-a2")):
            r = evidence(True)
            r["race"]["submissions"][1]["receipt"][field] = value
            with self.subTest(field=field):
                self.held(r)

    def test_losing_receipt_cannot_reuse_the_winner_source_or_receipt_id(self):
        r = evidence(True)
        r["race"]["submissions"][1]["receipt"] = clone(r["handoffs"][1]["receipt"])
        self.held(r)
        r = evidence(True)
        r["race"]["submissions"][1]["receipt"]["id"] = r["handoffs"][1]["receipt"]["id"]
        self.held(r)

    def test_losing_receipt_must_be_a_persisted_source(self):
        for value in (False, None, 0):
            r = evidence(True)
            r["race"]["submissions"][1]["receipt"]["persisted"] = value
            with self.subTest(persisted=value):
                self.held(r)

    def test_losing_receipt_from_a_conflicting_starting_version_holds(self):
        r = evidence(True)
        r["race"]["submissions"][1]["receipt"]["version"] = 99
        self.assertEqual(r["race"]["submissions"][1]["version"], 2)
        self.held(r)

    def test_each_required_top_level_source_is_mandatory(self):
        for key in evidence():
            r = evidence()
            del r[key]
            with self.subTest(missing=key):
                self.held(r)

    def test_every_runtime_event_and_correlation_is_required(self):
        for n in range(len(evidence()["events"])):
            r = evidence()
            del r["events"][n]
            with self.subTest(event=n):
                self.held(r)
        for key in ("issue", "attempt", "workflow", "assignment", "thread", "turn"):
            r = evidence()
            r["events"][7][key] = "synthetic-foreign"
            with self.subTest(binding=key):
                self.held(r)

    def test_ack_or_dispatch_without_history_is_not_execution(self):
        _, hist = pages()
        hist[("after", "synthetic-q", "last")]["turns"] = []
        self.held(history=hist)

    def test_thread_replacement_assignment_reuse_and_turn_reuse_hold(self):
        for index, key, value in ((2, "thread", "synthetic-new-q"), (1, "thread", "synthetic-q"),
                                  (2, "assignment", "synthetic-a1"), (2, "turn", "synthetic-turn-1")):
            r = evidence()
            r["assignments"][index][key] = value
            self.held(r)

    def test_sender_must_settle_before_recipient_dispatch(self):
        for index in (1, 2):
            r = evidence()
            r["events"][index * 5 + 1]["time"] = r["events"][index * 5 - 1]["time"] - 1
            self.held(r)

    def test_launch_intent_must_be_committed_before_dispatch(self):
        r = evidence()
        r["events"][5]["time"] = r["events"][6]["time"] + 1
        self.held(r)

    def test_actual_comment_readback_and_digest_binding_cannot_be_substituted(self):
        for slot in ("readback", "preclaim_readback"):
            for field in ("id", "author", "issue", "body"):
                r = evidence()
                r["handoffs"][0][slot][field] = "synthetic-changed"
                with self.subTest(slot=slot, field=field):
                    self.held(r)
        for slot, field in ((None, "registered_digest"), ("receipt", "digest"),
                            ("claim", "digest"), ("receipt", "assignment"),
                            ("claim", "comment"), ("intent", "winner")):
            r = evidence()
            target = r["handoffs"][1] if slot is None else r["handoffs"][1][slot]
            target[field] = "synthetic-foreign"
            self.held(r)

    def test_missing_receipt_transaction_intent_or_persistence_holds(self):
        for slot in ("receipt", "claim", "intent"):
            r = evidence()
            del r["handoffs"][1][slot]
            self.held(r)
        for slot in ("receipt", "intent"):
            r = evidence()
            r["handoffs"][1][slot]["persisted"] = False
            self.held(r)

    def test_each_negative_requires_observed_zero_not_unknown(self):
        for name in NEGATIVES:
            for field, value in (("starts", 1), ("transitions", 1), ("counter_delta", 1),
                                 ("starts", None), ("observed", False), ("audited", False)):
                r = evidence()
                r["negative_windows"][name][field] = value
                with self.subTest(case=name, field=field, value=value):
                    self.held(r)

    def test_only_one_qa_plan_counter_increment_is_allowed(self):
        for key in evidence()["counters_after"]:
            r = evidence()
            r["counters_after"][key] += 1
            self.held(r)
        r = evidence()
        r["counters_after"]["QA>PLAN"] = 0
        self.held(r)

    def test_race_requires_distinct_valid_comments_on_same_preclaim_state(self):
        for field, value in (("version", 3), ("assignment", "synthetic-a1"),
                             ("individually_valid", False), ("registered", False)):
            r = evidence(True)
            r["race"]["submissions"][1][field] = value
            self.held(r)
        r = evidence(True)
        r["race"]["submissions"][1] = clone(r["race"]["submissions"][0])
        self.held(r)

    def test_race_claimed_validity_cannot_replace_body_digest_or_receipt_proof(self):
        for field in ("body", "author", "issue"):
            r = evidence(True)
            r["race"]["submissions"][1]["comment"][field] = "synthetic-tampered"
            self.held(r)
        r = evidence(True)
        r["race"]["submissions"][1]["digest"] = "0" * 64
        self.held(r)

    def test_serialized_race_missing_overlap_or_second_winner_cannot_pass(self):
        for field, value in (("claim_enter", 129), ("accepted", True)):
            r = evidence(True)
            r["race"]["submissions"][1][field] = value
            self.held(r)
        r = evidence(True)
        del r["race"]["submissions"][1]["claim_enter"]
        self.held(r)

    def test_race_extra_intent_start_turn_or_replay_effect_holds(self):
        for field, value in (("durable_intents", []), ("a3_starts", 2),
                             ("a3_turns", ["synthetic-turn-3", "synthetic-orphan"]),
                             ("winner", "synthetic-unknown")):
            r = evidence(True)
            r["race"][field] = value
            self.held(r)
        r = evidence(True)
        r["race"]["durable_intents"] *= 2
        self.held(r)
        r = evidence(True)
        r["race"]["replay"]["starts"] = 1
        self.held(r)

    def test_missing_contested_evidence_is_not_a_clean_pass(self):
        r = evidence(True)
        del r["race"]
        self.held(r)

    def test_extra_orphan_turn_on_old_new_or_attached_thread_holds(self):
        for thread in ("synthetic-old", "synthetic-q", "synthetic-orphan"):
            inv, hist = pages()
            if thread == "synthetic-orphan":
                inv[("after", "last")]["threads"].append(thread)
                hist[("after", thread, None)] = {"turns": [], "next_cursor": None}
            hist[("after", thread, None)]["turns"].append(
                {"thread": thread, "turn": "synthetic-extra", "started": True,
                 "started_at": 140, "terminal": "completed"})
            self.held(inventory=inv, history=hist)

    def test_missing_visibility_pages_cursor_loops_and_lost_history_hold(self):
        for field in evidence()["observation"]:
            r = evidence()
            r["observation"][field] = [] if field == "dispatch_registry" else False
            self.held(r)
        inv, hist = pages()
        inv[("after", "last")]["next_cursor"] = "last"
        self.held(inventory=inv, history=hist)
        inv, hist = pages()
        hist[("after", "synthetic-q", "last")]["next_cursor"] = "last"
        self.held(inventory=inv, history=hist)
        inv, hist = pages()
        hist[("after", "synthetic-old", None)]["turns"] = []
        self.held(inventory=inv, history=hist)
        inv, hist = pages()
        del inv[("after", "last")]
        self.held(inventory=inv, history=hist)

    def test_duplicate_notifications_count_once_but_conflicts_hold(self):
        r = evidence()
        r["events"].append(clone(r["events"][2]))
        result, _ = self.assess(r)
        self.assertEqual((result["verdict"], result["starts"]), ("PASS", 3))
        r["events"][-1]["turn"] = "synthetic-conflict"
        self.held(r)

    def test_history_duplicate_counts_once_but_contradictory_duplicate_holds(self):
        _, hist = pages()
        original = hist[("after", "synthetic-q", None)]["turns"][0]
        hist[("after", "synthetic-q", None)]["turns"].append(clone(original))
        result, _ = self.assess(history=hist)
        self.assertEqual((result["verdict"], result["starts"]), ("PASS", 3))
        hist[("after", "synthetic-q", None)]["turns"][-1]["terminal"] = "failed"
        self.held(history=hist)

    def test_supplied_metrics_are_preserved_and_unavailable_metrics_stay_unknown(self):
        result, _ = self.assess()
        self.assertEqual(result["usage"], evidence()["metrics"]["usage"])
        self.assertEqual(result["duration"], evidence()["metrics"]["duration"])
        r = evidence()
        r["metrics"] = {"usage": [None] * 3, "duration": [None] * 3}
        result, _ = self.assess(r)
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(result["usage"], [None] * 3)
        self.assertEqual(result["duration"], [None] * 3)

    def test_reported_discrepancy_unsupported_setting_or_missing_request_holds(self):
        for field, value in (("reported_effort", "low"), ("requested_effort", None),
                             ("requested_model", "unsupported"), ("credential_scoped", False)):
            r = evidence()
            r["assignments"][1][field] = value
            self.held(r)

    def test_missing_rule_check_reassessment_or_final_settlement_holds(self):
        for field in ("bounded_delta", "time_reassessed", "xyz_reassessed", "permissions_reassessed"):
            r = evidence()
            r["specification"][field] = False
            self.held(r)
        for field, value in (("rule_checked", False), ("settled", False), ("further_launches", 1),
                             ("revision", "a" * 64), ("outcome", "CHANGES_REQUESTED")):
            r = evidence()
            r["final"][field] = value
            self.held(r)

    def test_loss_capture_gap_intervention_or_unsanitized_record_holds(self):
        for key, value in (("capture_errors", ["synthetic-gap"]),
                           ("interventions", ["manual-dispatch"]), ("lost_ack", True)):
            r = evidence()
            r[key] = value
            self.held(r)
        for field in ("sanitized", "persisted"):
            r = evidence()
            r["publication"][field] = False
            self.held(r)


if __name__ == "__main__":
    unittest.main()
