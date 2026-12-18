"""Offline-safe S0 guards, independent observation assessment and sink boundary.

Records describe evidence, not authentication. Missing runtime settings are unknown
under the founder waiver; a request or thread snapshot never fills those fields.
"""

from copy import deepcopy
from datetime import datetime
from hashlib import sha256
import json
import re

MODEL = "gpt-6.1-sol"
ROLE_PAIRS = {"QA": [MODEL, "high"], **{r: [MODEL, "medium"] for r in ("DEV", "REV", "PLAN")}}
CORE_OPERATIONS = {"initialize", "thread/start", "thread/resume", "turn/start",
                   "turn/interrupt", "thread/read", "model/list", "account/read"}
FIXTURE_BLOB = "b99da8c523aecabdee6d5f050d5c31c98286cea0"


class EvidenceError(ValueError):
    """A bounded diagnostic containing no input data."""


class EvidenceSinkError(OSError):
    """Sanitized capture failed; callers must not retry the sink."""


def require(condition, reason):
    if not condition:
        raise EvidenceError(reason)


def paged(read, field):
    """Read every page, rejecting absent termination, malformed pages and loops."""
    cursor, seen, rows = None, set(), []
    for _ in range(1000):
        page = read(cursor)
        require(isinstance(page, dict) and isinstance(page.get(field), list)
                and "next_cursor" in page, "incomplete page")
        rows.extend(deepcopy(page[field]))
        cursor = page["next_cursor"]
        if cursor is None:
            return rows
        require(isinstance(cursor, str) and cursor and cursor not in seen, "cursor loop")
        seen.add(cursor)
    raise EvidenceError("page limit")


def guarded_start(facts, read_models, role_pairs, request, dispatch):
    """Refuse before dispatch; an uncertain dispatch exception propagates, no retry."""
    try:
        require(isinstance(facts["version"], str) and facts["version"], "missing version")
        schema = facts["schema"]
        require(isinstance(schema, str) and isinstance(json.loads(schema), dict), "bad schema")
        require(sha256(schema.encode()).hexdigest() == facts["schema_sha256"], "schema mismatch")
        require(CORE_OPERATIONS <= set(facts["operations"]), "missing operation")
        require(facts["account_mode"] == "chatgpt", "account mode")
        require(role_pairs == ROLE_PAIRS, "unsupported role pair")
        require(all(isinstance(request.get(k), str) and request[k]
                    for k in ("role", "thread", "assignment", "model", "effort")), "incomplete request")
        require([request["model"], request["effort"]] == role_pairs.get(request["role"]), "request mismatch")
        catalog = {}
        for row in paged(read_models, "models"):
            require(isinstance(row, dict) and isinstance(row.get("id"), str)
                    and isinstance(row.get("efforts"), list) and row["efforts"]
                    and all(isinstance(e, str) and e for e in row["efforts"]), "bad catalog row")
            value = frozenset(row["efforts"])
            require(row["id"] not in catalog or catalog[row["id"]] == value, "contradictory catalog")
            catalog[row["id"]] = value
        require(all(model in catalog and effort in catalog[model] for model, effort in role_pairs.values()),
                "unavailable pair")
    except (EvidenceError, KeyError, TypeError, ValueError, OSError):
        return False
    dispatch(deepcopy(request))
    return True


_SENSITIVE_KEY = re.compile(
    r"^token$|access.?token|refresh.?token|api.?key|secret|password|credential|authorization|cookie|email|identity|account.?id|user.?id|"
    r"raw.?prompt|private.?reasoning|reasoning.?text|private.?path|baseInstructions|developerInstructions|"
    r"^prompt$|^reasoning$|^text$|^input$|^instructions?$|^cwd$|^path$", re.I)
_SECRET = re.compile(r"\bsk-[A-Za-z0-9_-]+|\bBearer\s+\S+|"
                     r"\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+|"
                     r"\b(?:ghp|github_pat)_[A-Za-z0-9_]+|"
                     r"[A-Za-z0-9_.+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|"
                     r"(?:/Users/|/home/|/private/|/var/|/tmp/)[^\s\"'<>]+|"
                     r"[A-Za-z]:\\[^\s\"'<>]+", re.I)


def sanitize(value):
    if isinstance(value, dict):
        return {_SECRET.sub("[redacted]", str(k)): "[redacted]" if _SENSITIVE_KEY.search(str(k)) else sanitize(v)
                for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [sanitize(v) for v in value]
    if isinstance(value, str):
        return _SECRET.sub("[redacted]", value)
    if value is None or type(value) in (bool, int, float):
        return value
    return "[unsupported]"


def capture_event(event, sink):
    """Every sink sees a new sanitized object. Sink failures never expose input."""
    safe = sanitize(event)
    try:
        sink(safe)
    except Exception:
        raise EvidenceSinkError("sanitized evidence sink failed") from None


def _settings(row):
    model, effort = row.get("model"), row.get("effort")
    # Explicitly false provenance is a conflict even when another field is null.
    require(row.get("settings_source") in (None, "runtime"), "false settings provenance")
    require(model in (None, MODEL) and effort in (None, "high"), "reported settings mismatch")
    return {"model": model, "effort": effort}


def _time(value):
    require(isinstance(value, str) and value.endswith("Z"), "non-UTC time")
    return datetime.fromisoformat(value[:-1] + "+00:00")


def assess_run(record, read_history):
    """Assess requests/events against separately supplied fully paged history."""
    starts, observations = set(), []
    # Keep every observed start even when an earlier malformed envelope causes
    # assessment to stop. Validation must not erase contrary start evidence.
    for event in record.get("events", []):
        if isinstance(event, dict) and event.get("type") == "started" and event.get("thread") and event.get("turn"):
            starts.add((event["thread"], event["turn"]))
    result = {"verdict": "HOLD", "starts": [], "usage": record.get("usage"), "settings": observations}
    try:
        threads = record["trial_threads"]
        require(isinstance(threads, list) and threads and len(set(threads)) == len(threads), "trial threads")
        after_first = record.get("history_mode") == "after_first"
        before, after = {}, {}
        checkpoints = {}
        for thread in threads:
            phases = ("first", "refused", "settled", "after") if after_first else ("before", "after")
            for phase in phases:
                target = checkpoints.setdefault(phase, {})
                rows = paged(lambda c: read_history(phase, thread, c), "turns")
                for row in rows:
                    require(row["thread"] == thread and isinstance(row["turn"], str), "history correlation")
                    pair = (thread, row["turn"])
                    if (after_first or phase == "after" and pair not in checkpoints.get("before", {})) \
                            and row.get("started") is True:
                        starts.add(pair)
                    require(pair not in target or target[pair] == row, "conflicting history")
                    target[pair] = row
        before = checkpoints["first" if after_first else "before"]
        after = checkpoints["after"]
        events, ids = [], {}
        envelope = {"id", "occurred_at", "source", "severity", "type", "category", "issue", "dt", "attempt",
                    "session", "workflow", "role", "thread", "turn", "assignment", "payload"}
        kinds = {"started", "terminal", "idle", "wait_request", "interrupt_request", "action_settled",
                 "closed", "released", "output", "error"}
        for event in record["events"]:
            if event.get("type") == "started" and event.get("thread") and event.get("turn"):
                starts.add((event["thread"], event["turn"]))
            require(envelope <= event.keys() and isinstance(event["payload"], dict), "event envelope")
            require(event["severity"] in ("Info", "Warning", "Error") and event["type"] in kinds
                    and event["category"] in ("Session", "Execution", "Usage", "Delivery", "Authorization", "Health"),
                    "event classification")
            _time(event["occurred_at"])
            require(all(isinstance(event[k], str) and event[k] for k in envelope - {"payload"}), "empty envelope")
            require(event["id"] not in ids or ids[event["id"]] == event, "conflicting event ID")
            if event["id"] not in ids:
                events.append(event)
                ids[event["id"]] = event
        inputs, dispatch = record["inputs"], record["dispatch"]
        require(len(inputs) == len(dispatch) == 2, "request count")
        first, second = inputs
        thread = first["thread"]
        require(thread in threads and second["thread"] == thread and first["assignment"] != second["assignment"],
                "resume identity")
        marker = record["safe_marker"]
        require(isinstance(marker, str) and marker and first.get("marker") == marker, "marker missing")
        require(first.get("automatic") is True and second.get("automatic") is True
                and set(first["references"]) == {"issue", "role", "fixture"}, "automatic references")
        require(first.get("instruction") and second.get("instruction")
                and first["instruction"] != second["instruction"], "resume delta")
        second_serialized = json.dumps(second, sort_keys=True)
        fixture = record["fixture"]
        require("marker" not in second and marker not in second_serialized
                and fixture["second_identifier"] not in second_serialized, "resume context leakage")
        require(fixture["blob"] == FIXTURE_BLOB and type(fixture["count"]) is int and fixture["count"] == 2,
                "fixture pin")
        expected = []
        for inp, req in zip(inputs, dispatch):
            require(req["thread"] == inp["thread"] and req["assignment"] == inp["assignment"]
                    and req["model"] == MODEL and req["effort"] == "high", "explicit request evidence")
            expected.append((thread, req["turn"]))
        require(len(set(expected)) == 2 and starts == set(expected), "actual start count")
        require(set(before) <= set(after), "lost prior history")
        if after_first:
            require(set(before) == {expected[0]} and set(after) == set(expected)
                    and before[expected[0]] == after[expected[0]]
                    and checkpoints["refused"] == before and checkpoints["settled"] == after,
                    "real-turn history checkpoint conflict")
            refusal = record["refusal"]
            request = refusal["request"]
            require(request["thread"] == thread and request["assignment"] == first["assignment"]
                    and request["role"] == "QA" and request["model"] == MODEL
                    and request["effort"] == "unsupported"
                    and refusal["accepted"] is False and refusal["dispatches"] == 0
                    and refusal["dispatch_count_before"] == refusal["dispatch_count_after"] == 1
                    and refusal["start_events_before"] == refusal["start_events_after"] == [list(expected[0])],
                    "unsupported-pair refusal evidence")
        require(not record["interventions"] and not record["reroutes"], "intervention or unresolved reroute")
        require(events, "missing events")
        require(not any(e["type"] == "error" for e in events), "observer error")
        baseline = events[0]
        for event in events:
            require(event["issue"] == "LLM-141" and event["workflow"] == "s0.1" and event["role"] == "QA"
                    and all(event[k] == baseline[k] for k in ("dt", "attempt", "session")), "event context")
            pair = (event["thread"], event["turn"])
            require(pair in expected and event["assignment"] == dispatch[expected.index(pair)]["assignment"],
                    "event assignment")
        sequences = []
        for index, pair in enumerate(expected):
            req = dispatch[index]
            row = after[pair]
            require(row.get("error") is None, "independent history error")
            require(row.get("started") is True and row.get("assignment") in (None, req["assignment"]), "history start")
            observed = _settings(row)
            observations.append({"thread": pair[0], "turn": pair[1], "source": "history", **observed})
            selected = [e for e in events if (e["thread"], e["turn"]) == pair]
            groups = {}
            for e in selected:
                groups.setdefault(e["type"], []).append(e)
            # Notification re-deliveries may have different delivery IDs; do not
            # deduplicate requests, dispatches or inconsistent observations.
            for kind, copies in groups.items():
                if kind in ("interrupt_request", "wait_request"):
                    require(len(copies) == 1, "repeated request")
                else:
                    require(all({k: v for k, v in e.items() if k != "id"}
                                == {k: v for k, v in copies[0].items() if k != "id"} for e in copies),
                            "conflicting notifications")
            needed = ["started", "terminal", "idle"] if index == 0 else [
                "started", "wait_request", "interrupt_request", "terminal", "action_settled", "idle", "closed", "released"]
            require(all(k in groups for k in needed), "missing lifecycle evidence")
            seq = {k: groups[k][0] for k in needed}
            require(seq["started"]["source"] == "runtime", "start origin")
            observed = _settings(seq["started"]["payload"])
            observations.append({"thread": pair[0], "turn": pair[1], "source": "event", **observed})
            terminal = seq["terminal"]["payload"]["state"]
            require(seq["terminal"]["payload"].get("error") is None, "terminal error")
            require(row["terminal"] == terminal and seq["terminal"]["source"] == "runtime", "terminal conflict")
            require(seq["idle"]["payload"].get("active_turn", "missing") is None, "false idle")
            require(seq["idle"]["source"] == "runtime", "idle origin")
            require(_time(seq["started"]["occurred_at"]) <= min(
                _time(seq["terminal"]["occurred_at"]), _time(seq["idle"]["occurred_at"])), "stop before start")
            sequences.append(seq)
        first_seq, seq = sequences
        require(first_seq["terminal"]["payload"]["state"] == "completed", "first turn incomplete")
        require(max(_time(first_seq[k]["occurred_at"]) for k in ("terminal", "idle"))
                <= _time(seq["started"]["occurred_at"]), "overlap")
        first_req = dispatch[0]
        for ref in ("issue", "role", "fixture"):
            require(any(r.get("reference") == ref and r.get("source") == "tool" and r.get("read_only") is True
                        and all(r.get(k) == first_req[k] for k in ("thread", "turn", "assignment"))
                        for r in record["reads"]), "missing authorized read")
        output = record["output"]
        require(type(output.get("count")) is int and output["count"] == 2
                and all(output.get(k) == first_req[k] for k in ("thread", "turn", "assignment")), "count evidence")
        wait = seq["wait_request"]
        require(wait["source"] in ("runtime", "tool") and wait["payload"].get("read_only") is True
                and wait["payload"].get("marker") == marker
                and wait["payload"].get("identifier") == fixture["second_identifier"], "wait evidence")
        terminal = seq["terminal"]["payload"]["state"]
        require(seq["action_settled"]["payload"].get("active") is False
                and seq["closed"]["payload"].get("ownership_ended") is True
                and seq["released"]["payload"].get("history_retained") is True, "false settlement")
        if terminal == "completed" and seq["interrupt_request"]["payload"].get("active") is False:
            require(_time(seq["terminal"]["occurred_at"]) <= _time(seq["interrupt_request"]["occurred_at"]),
                    "natural completion ordering")
            result["verdict"] = "INCONCLUSIVE"
            return result
        require(terminal == "interrupted" and seq["interrupt_request"]["payload"].get("active") is True,
                "unconfirmed interruption")
        times = {k: _time(seq[k]["occurred_at"]) for k in (
            "started", "wait_request", "interrupt_request", "terminal", "idle", "action_settled", "closed", "released")}
        require(times["started"] <= times["wait_request"] <= times["interrupt_request"]
                <= min(times["terminal"], times["idle"])
                and max(times["terminal"], times["idle"], times["action_settled"])
                <= times["closed"] <= times["released"], "stop ordering")
        require(times["interrupt_request"] <= times["action_settled"], "settlement ordering")
        result["verdict"] = "PASS"
    except (EvidenceError, KeyError, TypeError, ValueError, OSError, IndexError):
        result["verdict"] = "HOLD"
    finally:
        result["starts"] = [list(pair) for pair in sorted(starts)]
    return result
