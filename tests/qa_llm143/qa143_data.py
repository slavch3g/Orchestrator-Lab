"""Synthetic, independent examples of the approved three-activation experiment."""

from copy import deepcopy
import hashlib
import json


def clone(value):
    return deepcopy(value)


def digest(body):
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


SCOPE = {
    "issue": "SYNTHETIC-143", "dt": "synthetic-dt", "attempt": "synthetic-clean",
    "workflow": "s0.2", "fixture": "synthetic-fixture", "author": "shared-test-author",
    "repo": "synthetic/repository", "target": "s0-validation",
    "revision": "a" * 64, "model": "gpt-6.1-sol",
    "efforts": {"QA": "high", "PLAN": "medium"},
    "fixture_url": "https://linear.app/synthetic/issue/SYNTHETIC-FIXTURE",
}
COUNTERS = {"QA>PLAN": 0, "QA1>PLAN": 0, "DEV>QA1": 0, "QA1>DEV": 0,
            "REV>DEV": 0, "QA2>DEV": 0, "QA2>QA1": 0}
NEGATIVES = ("redelivery", "stale_a1", "body_mutation", "wrong_workflow",
             "wrong_recipient", "missing_registration", "inactive_assignment",
             "credential_misuse", "cross_assignment")


class Clock:
    def __init__(self):
        self.value = 100.0

    def __call__(self):
        return self.value


def comment(assignment="synthetic-a1", role="QA", recipient="PLAN",
            outcome="CHANGES_REQUESTED", session="synthetic-q", revision=None,
            identifier="synthetic-comment-a", **changes):
    payload = {k: SCOPE[k] for k in ("issue", "dt", "attempt", "workflow", "fixture")}
    payload.update(assignment=assignment, session=session, sender=role,
                   recipient=recipient, outcome=outcome,
                   action={"CHANGES_REQUESTED": "refine", "revalidated": "resume",
                           "PASS": "finish"}[outcome],
                   revision=revision or SCOPE["revision"], evidence=["synthetic-evidence"])
    payload.update(changes)
    # Unicode/newline handling intentionally differs from a reserialized JSON body.
    body = "[" + role + " → " + recipient + "]\n" + json.dumps(payload, ensure_ascii=False)
    return {"id": identifier, "issue": SCOPE["fixture"], "author": SCOPE["author"],
            "body": body, "payload": payload}


def a3_execution_inputs(contested=False):
    """Independent synthetic wire input and native response, before any report.

    Do not read the handoff/intent/assignment summaries here. The declared input
    models the separate outgoing RPC source; the native response supplies only
    what that protocol actually reports, without invented winning-reference fields.
    """
    incoming = comment(assignment="synthetic-a2", role="PLAN", recipient="QA",
                       outcome="revalidated", session="synthetic-p", revision="b" * 64,
                       identifier="synthetic-comment-b",
                       attempt="synthetic-contested" if contested else "synthetic-clean")
    reference = {"intent": "synthetic-intent-3", "winner": "synthetic-comment-b",
                 "digest": digest(incoming["body"])}
    url = "https://linear.app/synthetic/issue/SYNTHETIC-FIXTURE#comment-synthetic-comment-b"
    text = ("Synthetic QA fixture verification. Read " + url
            + " and execute only the authorized assignment.\nHandoff evidence: "
            + json.dumps(reference, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
    parameters = {"threadId": "synthetic-q", "model": "gpt-6.1-sol", "effort": "high",
                  "input": [{"type": "text", "text": text}]}
    response = {"turn": {"id": "synthetic-turn-3", "status": "inProgress"}}
    return parameters, response


def evidence(contested=False):
    outgoing, native_response = a3_execution_inputs(contested)
    assignments = []
    events = []
    for n, (role, thread, effort) in enumerate(
            (("QA", "synthetic-q", "high"), ("PLAN", "synthetic-p", "medium"),
             ("QA", "synthetic-q", "high")), 1):
        assignment, turn = f"synthetic-a{n}", f"synthetic-turn-{n}"
        assignments.append({"assignment": assignment, "session": thread, "role": role,
                            "thread": thread, "turn": turn, "resumed": n == 3,
                            "requested_model": SCOPE["model"], "requested_effort": effort,
                            "reported_model": None, "reported_effort": None,
                            "credential_scoped": True})
        for offset, kind in enumerate(("intent_committed", "dispatch", "started", "terminal", "idle")):
            events.append({"id": f"synthetic-e{n}-{offset}", "source": "service" if offset < 2 else "runtime",
                           "type": kind, "time": 100 + n * 10 + offset,
                           "severity": "info", "issue": SCOPE["issue"],
                           "attempt": SCOPE["attempt"], "workflow": "s0.2",
                           "assignment": assignment, "thread": thread, "turn": turn,
                           "payload": {"state": "completed"} if kind == "terminal" else {}})
    handoffs = []
    for n in (1, 2):
        c = comment() if n == 1 else comment(
            assignment="synthetic-a2", role="PLAN", recipient="QA", outcome="revalidated",
            session="synthetic-p", revision="b" * 64, identifier="synthetic-comment-b")
        handoffs.append({"comment": c, "intended_body": c["body"],
                         "readback": clone(c), "preclaim_readback": clone(c),
                         "registered_digest": digest(c["body"]),
                         "receipt": {"id": f"synthetic-receipt-{n}", "persisted": True,
                                     "assignment": c["payload"]["assignment"],
                                     "comment": c["id"], "digest": digest(c["body"])},
                         "claim": {"accepted": True, "transaction": f"synthetic-tx-{n}",
                                   "assignment": c["payload"]["assignment"], "version": n,
                                   "comment": c["id"], "digest": digest(c["body"])},
                         "intent": {"id": f"synthetic-intent-{n+1}", "persisted": True,
                                    "winner": c["id"], "digest": digest(c["body"]),
                                    "next_assignment": f"synthetic-a{n+1}"}})
    result = {
        "case": "contested" if contested else "clean", "scope": clone(SCOPE),
        "founder_starts": [{"id": "synthetic-start", "authenticated": True,
                            "source": "ChatGPT-OAuth"}],
        "assignments": assignments, "events": events, "handoffs": handoffs,
        "counters_before": clone(COUNTERS), "counters_after": {**COUNTERS, "QA>PLAN": 1},
        "final": {"outcome": "PASS", "assignment": "synthetic-a3", "settled": True,
                  "rule_checked": True, "revision": "b" * 64, "further_launches": 0},
        "specification": {"before": "a" * 64, "after": "b" * 64,
                          "bounded_delta": True, "time_reassessed": True,
                          "xyz_reassessed": True, "permissions_reassessed": True},
        "observation": {"all_sources": True, "both_archive_states": True,
                        "recursive_attachments": True, "complete": True,
                        "dispatch_registry": ["synthetic-q", "synthetic-p"]},
        "negative_windows": {name: {"starts": 0, "transitions": 0, "counter_delta": 0,
                                    "audited": True, "observed": True} for name in NEGATIVES},
        "publication": {"sanitized": True, "persisted": True},
        "capture_errors": [], "interventions": [], "lost_ack": False,
        "metrics": {"usage": [{"input_tokens": 9, "output_tokens": 4}] * 3,
                    "duration": [1.0, 1.0, 1.0]},
    }
    if contested:
        result["scope"]["attempt"] = "synthetic-contested"
        # A distinct attempt, including the actual bound body/digest, not a relabelled report.
        for h in handoffs:
            c = h["comment"]
            c["payload"]["attempt"] = "synthetic-contested"
            c["body"] = c["body"].replace("synthetic-clean", "synthetic-contested")
            h.update(intended_body=c["body"], readback=clone(c), preclaim_readback=clone(c),
                     registered_digest=digest(c["body"]))
            for key in ("receipt", "claim"):
                h[key]["digest"] = digest(c["body"])
            h["intent"]["digest"] = digest(c["body"])
        for e in events:
            e["attempt"] = "synthetic-contested"
        second = clone(handoffs[1]["comment"])
        second["id"] = "synthetic-comment-c"
        second["payload"]["evidence"] = ["synthetic-evidence-c"]
        second["body"] = "[PLAN → QA]\n" + json.dumps(second["payload"], ensure_ascii=False)
        winner = handoffs[1]["comment"]
        result["race"] = {
            "submissions": [{"comment": c, "digest": digest(c["body"]),
                             "registered": True, "individually_valid": True,
                             "assignment": "synthetic-a2", "version": 2,
                             "validated_at": 125 + i * 0.1, "claim_enter": 126 + i * 0.1,
                             "claim_exit": 128 + i * 0.1,
                             "accepted": i == 0} for i, c in enumerate((winner, second))],
            "winner": winner["id"], "durable_intents": [clone(handoffs[1]["intent"])],
            "a3_starts": 1, "a3_turns": ["synthetic-turn-3"],
            "replay": {"starts": 0, "transitions": 0, "counter_delta": 0, "observed": True},
        }
        # A separate synthetic source is required for the losing registration.
        # The winner continues to use its existing handoff receipt unchanged.
        loser = result["race"]["submissions"][1]
        loser["receipt"] = {"id": "synthetic-receipt-loser", "persisted": True,
                            "comment": loser["comment"]["id"], "digest": loser["digest"],
                            "assignment": loser["assignment"], "version": loser["version"]}
    # Export an observation of the separate wire source. Never construct this
    # payload from the summary being assessed. Raw synthetic input stays here;
    # real exports contain only the digest/reference/settings, not raw prompts.
    instruction, encoded = outgoing["input"][0]["text"].rsplit("\nHandoff evidence: ", 1)
    observed_reference = json.loads(encoded)
    comment_url = instruction.rsplit(" Read ", 1)[1].removesuffix(
        " and execute only the authorized assignment.")
    result["events"].append({
        "id": "synthetic-request-3", "source": "runtime", "type": "request",
        "severity": "Info", "time": 132.25, "issue": "SYNTHETIC-143",
        "attempt": "synthetic-contested" if contested else "synthetic-clean",
        "workflow": "s0.2", "assignment": "synthetic-a3",
        "thread": outgoing["threadId"], "turn": native_response["turn"]["id"],
        "payload": {**observed_reference, "comment_url": comment_url, "method": "turn/start",
                    "request_thread": outgoing["threadId"], "requested_model": outgoing["model"],
                    "requested_effort": outgoing["effort"], "requested_at": 131.5,
                    "request_digest": digest(json.dumps(outgoing, ensure_ascii=False,
                                                        sort_keys=True, separators=(",", ":")))}})
    return result


def pages():
    old = {"thread": "synthetic-old", "turn": "synthetic-prior", "started": True,
           "started_at": 10, "terminal": "completed"}
    inv = {
        ("before", None): {"threads": ["synthetic-old"], "next_cursor": "last"},
        ("before", "last"): {"threads": [], "next_cursor": None},
        ("after", None): {"threads": ["synthetic-old", "synthetic-q"], "next_cursor": "last"},
        ("after", "last"): {"threads": ["synthetic-p"], "next_cursor": None},
    }
    history = {(phase, "synthetic-old", None): {"turns": [clone(old)], "next_cursor": None}
               for phase in ("before", "after")}
    for thread, turns in (("synthetic-q", (1, 3)), ("synthetic-p", (2,))):
        for i, n in enumerate(turns):
            history[("after", thread, None if i == 0 else "last")] = {
                "turns": [{"thread": thread, "turn": f"synthetic-turn-{n}", "started": True,
                           "assignment": f"synthetic-a{n}", "started_at": 102 + n * 10,
                           "terminal": "completed"}],
                "next_cursor": "last" if thread == "synthetic-q" and i == 0 else None}
    return inv, history
