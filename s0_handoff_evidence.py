"""Fail-closed reconciliation of normalized private S0 handoff observations.

The caller supplies actual immutable source records and the independent history
observer. Flags cannot substitute for bodies, receipts, native starts or history.
No clock/history exception from another experiment is applied here.
"""

from copy import deepcopy
import math
import re

from s0_contract import MODEL, sanitize
from s0_evidence import Incomplete, need, pages, timestamp
from s0_timing import ClockChecks
from s0_handoff_service import BINDINGS, COUNTERS, parse_comment

REQUIRED = {"case", "scope", "founder_starts", "assignments", "events", "handoffs",
            "counters_before", "counters_after", "final", "specification", "observation",
            "negative_windows", "publication", "capture_errors", "interventions", "lost_ack", "metrics"}
NEGATIVES = {"redelivery", "stale_a1", "body_mutation", "wrong_workflow", "wrong_recipient",
             "missing_registration", "inactive_assignment", "credential_misuse", "cross_assignment"}
KINDS = ("intent_committed", "dispatch", "started", "terminal", "idle")


def zero_window(window, audited=False):
    need(window["observed"] is True)
    if audited:
        need(window["audited"] is True)
    need(all(type(window[k]) is int and window[k] == 0 for k in ("starts", "transitions", "counter_delta")))


def reported_settings(value, model, effort):
    need(isinstance(value, dict))
    need(value.get("model") in (None, model))
    for field in ("effort", "reasoningEffort"):
        need(value.get(field) in (None, effort))


def bind_comment(handoff, scope, assignment, revision, version, next_assignment):
    comment = handoff["comment"]
    payload, body_digest = parse_comment(comment, scope, {**assignment, "index": version - 1}, revision)
    need(handoff["intended_body"] == comment["body"])
    for readback in (handoff["readback"], handoff["preclaim_readback"]):
        need(all(readback[k] == comment[k] for k in ("id", "author", "issue", "body")))
        need(parse_comment(readback, scope, {**assignment, "index": version - 1}, revision)
             == (payload, body_digest))
    need(handoff["registered_digest"] == body_digest)
    receipt, claim, intent = handoff["receipt"], handoff["claim"], handoff["intent"]
    need(receipt["id"] and receipt["persisted"] is True and claim["transaction"])
    for source in (receipt, claim):
        need(source["assignment"] == assignment["assignment"] and source["comment"] == comment["id"]
             and source["digest"] == body_digest)
    need(claim["accepted"] is True and type(claim["version"]) is int and claim["version"] == version)
    if "version" in receipt:
        need(type(receipt["version"]) is int and receipt["version"] == claim["version"])
    need(intent["id"] and intent["persisted"] is True and intent["winner"] == comment["id"]
         and intent["next_assignment"] == next_assignment["assignment"])
    return payload, body_digest


def assess_handoff(record, read_inventory, read_history):
    result = {"verdict": "HOLD", "starts": None, "qa_resumes": None, "usage": None, "duration": None, "timing": [], "warnings": []}
    try:
        need(isinstance(record, dict) and REQUIRED <= set(record))
        r, scope = record, record["scope"]
        clocks = ClockChecks(r, result["timing"])
        need(all(isinstance(scope[k], str) and scope[k] for k in
                 (*BINDINGS, "repo", "target", "author", "revision", "model")))
        need(scope["workflow"] == "s0.2" and scope["model"] == MODEL
             and scope["efforts"] == {"QA": "high", "PLAN": "medium"}
             and scope["fixture"] != scope["issue"])
        need(r["case"] in ("clean", "contested"))
        need(r["capture_errors"] == [] and r["interventions"] == [] and r["lost_ack"] is False)
        need(r["publication"]["sanitized"] is True and r["publication"]["persisted"] is True)
        need(len(r["founder_starts"]) == 1)
        founder = r["founder_starts"][0]
        need(founder["id"] and founder["authenticated"] is True and founder["source"] == "ChatGPT-OAuth")

        assignments = r["assignments"]
        need(len(assignments) == 3)
        need([a["role"] for a in assignments] == ["QA", "PLAN", "QA"])
        for field in ("assignment", "turn"):
            need(len({a[field] for a in assignments}) == 3 and all(a[field] for a in assignments))
        need(all(a["session"] and a["thread"] for a in assignments))
        need(assignments[0]["thread"] == assignments[2]["thread"] != assignments[1]["thread"])
        need(assignments[0]["session"] == assignments[2]["session"] != assignments[1]["session"])
        need([a["resumed"] for a in assignments] == [False, False, True])
        for a in assignments:
            effort = scope["efforts"][a["role"]]
            need(a["requested_model"] == MODEL and a["requested_effort"] == effort
                 and a["reported_model"] in (None, MODEL) and a["reported_effort"] in (None, effort)
                 and a["credential_scoped"] is True)

        need(set(r["counters_before"]) == set(r["counters_after"]) == set(COUNTERS))
        for key in COUNTERS:
            before, after = r["counters_before"][key], r["counters_after"][key]
            need(type(before) is int and type(after) is int and before >= 0
                 and after == before + (1 if key == "QA>PLAN" else 0))
        specification, final = r["specification"], r["final"]
        need(specification["before"] == scope["revision"] and specification["before"] != specification["after"])
        need(all(specification[k] is True for k in
                 ("bounded_delta", "time_reassessed", "xyz_reassessed", "permissions_reassessed")))
        need(final["outcome"] == "PASS" and final["assignment"] == assignments[2]["assignment"]
             and final["settled"] is True and final["rule_checked"] is True
             and final["revision"] == specification["after"]
             and type(final["further_launches"]) is int and final["further_launches"] == 0)
        need(len(r["handoffs"]) == 2)
        handoffs = r["handoffs"]
        first, _ = bind_comment(handoffs[0], scope, assignments[0], specification["before"], 1, assignments[1])
        second, _ = bind_comment(handoffs[1], scope, assignments[1], specification["before"], 2, assignments[2])
        need(first["revision"] == specification["before"] and second["revision"] == specification["after"])
        for field, slot in (("id", "receipt"), ("transaction", "claim"), ("id", "intent")):
            need(handoffs[0][slot][field] != handoffs[1][slot][field])

        events = {}
        for event in r["events"]:
            need(all(k in event for k in ("id", "source", "severity", "type", "time", "payload")))
            need(event["id"] and (event["id"] not in events or event == events[event["id"]]))
            need(sanitize(event) == event)
            timestamp(event["time"])
            if any(k in event["payload"] for k in ("model", "effort", "reasoningEffort")):
                assignment = next(a for a in assignments if a["assignment"] == event["assignment"])
                need(all(event[k] == scope[k] for k in ("issue", "attempt", "workflow")))
                need(event["thread"] == assignment["thread"] and event["turn"] == assignment["turn"])
                reported_settings(event["payload"], assignment["requested_model"], assignment["requested_effort"])
            if event["type"] == "request":
                assignment = next(a for a in assignments if a["assignment"] == event["assignment"])
                need(event["source"] == "runtime"
                     and all(event[k] == scope[k] for k in ("issue", "attempt", "workflow")))
                need(event["thread"] == assignment["thread"] and event["turn"] == assignment["turn"])
                need(event["payload"]["request_thread"] == assignment["thread"]
                     and event["payload"]["requested_model"] == assignment["requested_model"]
                     and event["payload"]["requested_effort"] == assignment["requested_effort"])
            events[event["id"]] = event
        need(len([e for e in events.values() if e["type"] in KINDS]) == 15)
        native_starts = [e for e in events.values() if e["type"] == "started"]
        if clocks.sources is not None and "native_frames" in clocks.sources:
            frames = clocks.sources["native_frames"]
            need(isinstance(frames, list) and len(frames) == len(native_starts))
            pairs = set()
            for frame in frames:
                need(frame["method"] == "turn/started")
                p = frame["params"]
                pair = (p["threadId"], p["turn"]["id"])
                need(pair not in pairs)
                pairs.add(pair)
                observed = next(e for e in native_starts if (e["thread"], e["turn"]) == pair)
                need(observed["payload"]["native_started_at"] == p["turn"].get("createdAt", p["turn"].get("startedAt")))
        required = []
        for a in assignments:
            row = {}
            for kind in KINDS:
                found = [e for e in events.values() if e["type"] == kind and e.get("assignment") == a["assignment"]]
                need(len(found) == 1)
                event = found[0]
                need(event["source"] == ("service" if kind in KINDS[:2] else "runtime")
                     and event["severity"].lower() == "info")
                need(all(event[k] == scope[k] for k in ("issue", "attempt", "workflow")))
                need(event["thread"] == a["thread"] and event["turn"] == a["turn"])
                row[kind] = event
            receipt = row["started"]["payload"].get("reservation_receipt")
            proof = None
            if "native_started_at" in row["started"]["payload"]:
                need(receipt is not None, "missing_reservation_receipt")
            if receipt is not None:
                need(receipt["assignment"] == a["assignment"] and receipt["intent"])
                need(timestamp(receipt["service_time"]) == row["dispatch"]["time"])
                need(timestamp(receipt["received_at"]) <= row["started"]["time"], "reservation_after_start")
                if required:
                    prior = assignments[len(required) - 1]
                    predecessor = receipt["predecessor"]
                    need(all(predecessor[k] == prior[k] for k in ("assignment", "thread", "turn")))
                    need(predecessor["terminal"] == "completed" and predecessor["idle"] is True)
                    need(receipt["intent"] == handoffs[len(required) - 1]["intent"]["id"])
                    need(max(required[-1][k]["time"] for k in ("terminal", "idle")) <= receipt["received_at"])
                else:
                    need(receipt["predecessor"] is None)
                proof = "committed_intent_and_correlated_reservation_predecessor_receipt"
                native_time = row["started"]["payload"].get("native_started_at")
                if native_time is not None:
                    need(clocks.ordered(receipt["received_at"], timestamp(native_time), "runtime", "native",
                                        "reservation_native_start", proof=proof), "native_start_before_reservation_receipt")
            row["causal_proof"] = proof
            need(row["intent_committed"]["time"] <= row["dispatch"]["time"], "intent_after_reservation")
            need(clocks.ordered(row["dispatch"]["time"], row["started"]["time"],
                                "service", "runtime", "reserved_native_start", proof=proof), "unproven_reservation_start_order")
            need(row["started"]["time"] <= row["terminal"]["time"]
                 and row["started"]["time"] <= row["idle"]["time"]
                 and row["terminal"]["payload"]["state"] == "completed")
            if required:
                need(clocks.ordered(max(required[-1][k]["time"] for k in ("terminal", "idle")),
                                    row["dispatch"]["time"], "runtime", "service", "sender_settlement_dispatch", proof=proof), "unproven_sender_settlement_order")
            required.append(row)

        observation = r["observation"]
        need(all(observation[k] is True for k in
                 ("all_sources", "both_archive_states", "recursive_attachments", "complete")))
        need(set(observation["dispatch_registry"]) == {a["thread"] for a in assignments})
        inventories = {phase: pages(lambda c: read_inventory(phase, c), "threads", lambda t: t)
                       for phase in ("before", "after")}
        need(set(inventories["before"]) <= set(inventories["after"]))
        histories = {}
        # A new thread absent from the complete prior inventory is not read
        # before materialization. Absence comes from inventory, not an empty stub.
        for phase in ("before", "after"):
            turns = {}
            for thread in inventories[phase]:
                history = pages(lambda c: read_history(phase, thread, c), "turns", lambda t: t["turn"])
                for turn, row in history.items():
                    need(row["thread"] == thread and type(row["started"]) is bool)
                    turns[(thread, turn)] = row
            histories[phase] = turns
        need(all(histories["after"].get(key) == value for key, value in histories["before"].items()))
        new = {key: value for key, value in histories["after"].items() if key not in histories["before"]}
        expected = {(a["thread"], a["turn"]) for a in assignments}
        need(set(new) == expected and all(row["started"] is True for row in new.values()))
        result["starts"] = len(new)
        for index, a in enumerate(assignments):
            row = new[(a["thread"], a["turn"])]
            need(row["terminal"] == "completed" and row.get("error") is None)
            need(row.get("assignment", a["assignment"]) == a["assignment"])
            need(clocks.native_start(timestamp(row["started_at"]), required[index]["started"],
                                     proof=required[index]["causal_proof"]), "unproven_native_start")
            reported_settings(row, a["requested_model"], a["requested_effort"])

        # Native starts/history establish the actual turn, but do not report
        # which comment was supplied. That reference comes from the real
        # turn/start request boundary, not from an invented native field.
        a3, returned = assignments[2], handoffs[1]
        intent = returned["intent"]
        binding = {"intent": intent["id"], "winner": returned["comment"]["id"],
                   "digest": returned["registered_digest"]}
        need(intent["digest"] == binding["digest"])
        requests = [e for e in events.values() if e["type"] == "request"
                    and e.get("assignment") == a3["assignment"]]
        need(len(requests) == 1)
        request = requests[0]
        need(request["source"] == "runtime" and request["severity"].lower() == "info")
        need(all(request[k] == scope[k] for k in ("issue", "attempt", "workflow")))
        need(request["thread"] == a3["thread"] and request["turn"] == a3["turn"])
        payload = request["payload"]
        need(all(payload[k] == value for k, value in binding.items()))
        need(payload["method"] == "turn/start" and payload["request_thread"] == a3["thread"]
             and payload["requested_model"] == a3["requested_model"]
             and payload["requested_effort"] == a3["requested_effort"])
        need(isinstance(payload["request_digest"], str)
             and re.fullmatch(r"[0-9a-f]{64}", payload["request_digest"]))
        need(payload["comment_url"].startswith("https://linear.app/")
             and payload["comment_url"].endswith("#comment-" + binding["winner"]))
        if scope.get("fixture_url"):
            need(payload["comment_url"] == scope["fixture_url"] + "#comment-" + binding["winner"])
        when = timestamp(payload["requested_at"])
        reservation = required[2]["started"]["payload"].get("reservation_receipt")
        if reservation is not None:
            need(timestamp(reservation["received_at"]) <= when, "reservation_after_request")
        need(clocks.ordered(required[2]["dispatch"]["time"], when, "service", "runtime", "reservation_request",
                            proof=required[2]["causal_proof"]), "unproven_reservation_request_order")
        need(when <= required[2]["started"]["time"], "request_after_start")
        native_time = required[2]["started"]["payload"].get("native_started_at")
        if native_time is not None:
            need(clocks.ordered(when, timestamp(native_time), "runtime", "native", "request_native_start",
                                proof=required[2]["causal_proof"]), "native_start_before_request")
        need(when <= request["time"] <= required[2]["terminal"]["time"])
        for kind in ("intent_committed", "dispatch", "started"):
            observed = required[2][kind]["payload"]
            need(all(observed[k] == value for k, value in binding.items() if k in observed))
        native = new[(a3["thread"], a3["turn"])]
        need(all(native[k] == value for k, value in binding.items() if k in native))

        need(set(r["negative_windows"]) >= NEGATIVES)
        for window in r["negative_windows"].values():
            zero_window(window, audited=True)
        if r["case"] == "contested":
            race = r["race"]
            submissions = race["submissions"]
            need(len(submissions) == 2)
            need(len({s["comment"]["id"] for s in submissions}) == 2
                 and len({s["digest"] for s in submissions}) == 2)
            preclaim_version = handoffs[1]["claim"]["version"]
            receipts = {}
            for submission in submissions:
                payload, body_digest = parse_comment(submission["comment"], scope,
                    {**assignments[1], "index": 1}, specification["before"])
                need(body_digest == submission["digest"] and payload["revision"] == specification["after"])
                # The winner's existing handoff receipt is already a source.
                # Reuse it rather than demand a duplicate representation. There
                # is no such source for the loser unless it was actually captured.
                receipt = submission.get("receipt")
                if receipt is None and submission["comment"]["id"] == handoffs[1]["comment"]["id"]:
                    receipt = handoffs[1]["receipt"]
                need(receipt["id"] and receipt["persisted"] is True
                     and receipt["comment"] == submission["comment"]["id"]
                     and receipt["digest"] == body_digest
                     and receipt["assignment"] == assignments[1]["assignment"])
                if "version" in receipt:
                    need(type(receipt["version"]) is int and receipt["version"] == preclaim_version)
                receipts[submission["comment"]["id"]] = receipt
                need(submission["registered"] is True and submission["individually_valid"] is True
                     and submission["assignment"] == assignments[1]["assignment"]
                     and type(submission["version"]) is int and submission["version"] == preclaim_version)
                need(timestamp(submission["validated_at"]) <= timestamp(submission["claim_enter"])
                     < timestamp(submission["claim_exit"]))
                need(type(submission["accepted"]) is bool)
            need(max(s["claim_enter"] for s in submissions) < min(s["claim_exit"] for s in submissions))
            # Both checks must finish before either claim window exits.
            need(max(s["validated_at"] for s in submissions) <= min(s["claim_exit"] for s in submissions))
            winners = [s for s in submissions if s["accepted"]]
            need(len(winners) == 1 and winners[0]["comment"] == handoffs[1]["comment"]
                 and race["winner"] == winners[0]["comment"]["id"]
                 and receipts[race["winner"]] == handoffs[1]["receipt"]
                 and len({receipt["id"] for receipt in receipts.values()}) == 2)
            need(race["durable_intents"] == [handoffs[1]["intent"]]
                 and type(race["a3_starts"]) is int and race["a3_starts"] == 1
                 and race["a3_turns"] == [assignments[2]["turn"]])
            zero_window(race["replay"])

        metrics = r["metrics"]
        for key in ("usage", "duration"):
            need(isinstance(metrics[key], list) and len(metrics[key]) == 3)
        for value in metrics["duration"]:
            need(value is None or (type(value) in (float, int) and math.isfinite(value) and value >= 0))
        for value in metrics["usage"]:
            need(value is None or (isinstance(value, dict) and bool(value)
                 and all(type(n) is int and n >= 0 for n in value.values())))
        result.update(verdict="PASS", qa_resumes=1, usage=deepcopy(metrics["usage"]),
                      duration=deepcopy(metrics["duration"]), warnings=clocks.warnings())
    except Incomplete as exc:
        result["hold_reason"] = str(exc)
    except Exception:
        # Missing pages, malformed records and conflicting source observations
        # stay unknown/HOLD. No source body or private diagnostics enter output.
        pass
    return result
