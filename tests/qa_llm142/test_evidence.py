"""Independent acceptance oracle challenges against the DEV-owned assessor."""

import importlib
import unittest

from fixtures import clone, evidence, pages


class FixtureChecks(unittest.TestCase):
    def test_inventory_excludes_unmaterialized_new_thread_before_dispatch(self):
        inventory, history = pages()
        self.assertNotIn(("before", "new-thread", None), history)
        self.assertEqual(inventory[("before", "last")]["next_cursor"], None)
        self.assertEqual(inventory[("after", "new")]["threads"], ["new-thread"])

    def test_positive_trace_is_one_start_and_one_correlated_result(self):
        r = evidence()
        self.assertEqual(sum(e["type"] == "started" for e in r["events"]), 1)
        self.assertEqual(r["status"]["result"], r["events"][5]["payload"]["output"])
        self.assertEqual(set(r["negative_starts"].values()), {0})


class EvidenceChecks(unittest.TestCase):
    def setUp(self):
        self.candidate = importlib.import_module("s0_control")

    def assess(self, record=None, inventory=None, history=None):
        r = evidence() if record is None else record
        default_inventory, default_history = pages()
        inventory = default_inventory if inventory is None else inventory
        history = default_history if history is None else history
        calls = []

        def read_inventory(phase, cursor):
            calls.append((phase, cursor))
            if len(calls) > 40:
                raise AssertionError("unbounded evidence pagination")
            return clone(inventory[(phase, cursor)])

        def read_history(phase, thread, cursor):
            calls.append((phase, thread, cursor))
            if len(calls) > 40:
                raise AssertionError("unbounded evidence pagination")
            return clone(history[(phase, thread, cursor)])

        result = self.candidate.assess_trial(clone(r), read_inventory, read_history)
        self.assertIn(result["verdict"], ("PASS", "HOLD"))
        return result, calls

    def held(self, record=None, inventory=None, history=None):
        result, _ = self.assess(record, inventory, history)
        self.assertEqual(result["verdict"], "HOLD")

    def test_complete_control_pages_all_sources_and_counts_new_materialized_thread(self):
        result, calls = self.assess()
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(result["starts"], 1)
        for key in [("before", "last"), ("after", "new"),
                    ("before", "old-thread", "last"), ("after", "new-thread", "last")]:
            self.assertIn(key, calls)
        self.assertNotIn(("before", "new-thread", None), calls)

    def test_receipt_heartbeat_or_dispatch_alone_cannot_pass(self):
        for keep in ({"authorized", "pending"}, {"authorized", "pending", "claimed", "dispatch"}):
            r = evidence()
            r["events"] = [e for e in r["events"] if e["type"] in keep]
            self.held(r)

    def test_each_mandatory_source_and_correlation_is_required(self):
        for n in range(len(evidence()["events"])):
            r = evidence()
            del r["events"][n]
            with self.subTest(missing=n):
                self.held(r)
        for field in ("command", "attempt", "assignment", "thread", "turn", "daemon"):
            r = evidence()
            r["events"][4][field] = "foreign"
            with self.subTest(correlation=field):
                self.held(r)

    def test_chatgpt_oauth_cannot_be_substituted_by_generic_client(self):
        for field, value in (("source", "generic-client"), ("oauth", False),
                             ("command", "foreign"), ("request_key", "foreign")):
            r = evidence()
            r["chatgpt"][field] = value
            self.held(r)

    def test_matching_challenge_persisted_status_and_fresh_timestamps_required(self):
        for field, value in (("state", "Running"), ("persisted", False), ("fresh", False),
                             ("updated_at", 200), ("observed_at", 90),
                             ("command", "foreign"), ("result", "wrong-challenge: 2")):
            r = evidence()
            r["status"][field] = value
            with self.subTest(field=field):
                self.held(r)

    def test_history_extra_start_in_preexisting_thread_cannot_hide(self):
        inventory, history = pages()
        history[("after", "old-thread", None)]["turns"].append(
            {"thread": "old-thread", "turn": "unexpected", "started": True,
             "terminal": "completed", "started_at": 106})
        self.held(inventory=inventory, history=history)

    def test_inventory_new_unexpected_thread_cannot_hide(self):
        inventory, history = pages()
        inventory[("after", "new")]["threads"].append("unexpected-thread")
        history[("after", "unexpected-thread", None)] = {"turns": [
            {"thread": "unexpected-thread", "turn": "unexpected", "started": True,
             "terminal": "completed", "started_at": 106}], "next_cursor": None}
        self.held(inventory=inventory, history=history)

    def test_lost_prior_history_and_disappearing_thread_hold(self):
        inventory, history = pages()
        history[("after", "old-thread", None)]["turns"] = []
        self.held(inventory=inventory, history=history)
        inventory, history = pages()
        inventory[("after", None)]["threads"] = []
        self.held(inventory=inventory, history=history)

    def test_missing_looping_or_conflicting_pages_hold(self):
        inventory, history = pages()
        del history[("after", "new-thread", "last")]
        self.held(inventory=inventory, history=history)
        inventory, history = pages()
        inventory[("after", "new")]["next_cursor"] = "new"
        self.held(inventory=inventory, history=history)
        inventory, history = pages()
        history[("after", "new-thread", "last")]["turns"] = [
            {"thread": "new-thread", "turn": "turn-a", "started": False, "terminal": "failed"}]
        self.held(inventory=inventory, history=history)

    def test_duplicate_notifications_count_once_but_conflicts_hold(self):
        r = evidence()
        r["events"].append(clone(r["events"][4]))
        result, _ = self.assess(r)
        self.assertEqual((result["verdict"], result["starts"]), ("PASS", 1))
        r["events"][-1]["payload"]["model"] = "wrong-model"
        self.held(r)

    def test_reported_start_and_independent_native_start_must_agree(self):
        inventory, history = pages()
        history[("after", "new-thread", None)]["turns"][0]["started"] = False
        self.held(inventory=inventory, history=history)
        inventory, history = pages()
        history[("after", "new-thread", None)]["turns"][0]["terminal"] = "failed"
        self.held(inventory=inventory, history=history)

    def test_each_negative_requires_observed_zero_not_unknown(self):
        for case in evidence()["negative_starts"]:
            for value in (None, 1):
                r = evidence()
                r["negative_starts"][case] = value
                self.held(r)

    def test_intervention_error_or_incomplete_capture_holds(self):
        for field in ("interventions", "capture_errors", "history_errors"):
            r = evidence()
            r[field].append("synthetic-failure")
            self.held(r)
        r = evidence()
        r["events"][5]["payload"]["error"] = "synthetic-runtime-error"
        self.held(r)

    def test_settings_waiver_retains_unknowns_but_never_mismatches(self):
        result, _ = self.assess()
        self.assertIsNone(result["settings"]["runtime_model"])
        self.assertIsNone(result["settings"]["runtime_effort"])
        for field, value in (("requested_model", None), ("requested_effort", None),
                             ("catalog_supported", False), ("runtime_model", "wrong-model"),
                             ("runtime_effort", "low"), ("reroutes", ["unresolved"])):
            r = evidence()
            r["settings"][field] = value
            self.held(r)

    def test_reported_event_and_history_settings_conflicts_hold(self):
        r = evidence()
        r["events"][4]["payload"]["effort"] = "low"
        self.held(r)
        inventory, history = pages()
        history[("after", "new-thread", None)]["turns"][0]["model"] = "wrong-model"
        self.held(inventory=inventory, history=history)

    def test_new_thread_history_must_belong_to_measured_window(self):
        inventory, history = pages()
        history[("after", "new-thread", None)]["turns"][0]["started_at"] = 50
        self.held(inventory=inventory, history=history)

    def test_usage_waiver_does_not_transfer_from_previous_issue(self):
        result, _ = self.assess()
        self.assertEqual(result["usage"], {"input_tokens": 9, "output_tokens": 4})
        self.assertEqual(result["duration"], 2.0)
        r = evidence()
        r["usage"] = None
        r["duration"] = None
        result, _ = self.assess(r)
        self.assertEqual(result["usage"], {"input_tokens": 9, "output_tokens": 4})
        self.assertEqual(result["duration"], 2.0)
        # Genuine absence remains unknown. Observed values must not be discarded.
        r = evidence()
        r["usage"] = None
        r["duration"] = None
        r["events"][5]["payload"].update(usage=None, duration=None)
        result, _ = self.assess(r)
        self.assertIsNone(result["usage"])
        self.assertIsNone(result["duration"])

    def test_bad_utc_order_or_foreign_envelope_holds(self):
        r = evidence()
        r["events"][4]["time"] = 90
        self.held(r)
        for field in ("id", "source", "category", "severity", "time"):
            r = evidence()
            del r["events"][4][field]
            self.held(r)


if __name__ == "__main__":
    unittest.main()
