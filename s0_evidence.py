"""Independent evidence reconciliation. Synthetic PASS never grants live authority."""

from copy import deepcopy
import math

from s0_contract import MODEL
from s0_timing import ClockChecks, seconds


class Incomplete(ValueError):
    pass


def need(condition, reason="incomplete_evidence"):
    if not condition:
        raise Incomplete(reason)


def timestamp(value):
    need(type(value) in (int, float) and math.isfinite(value))
    return value


def pages(read, field, key):
    cursor, seen, rows = None, set(), {}
    for _ in range(1000):
        need(cursor not in seen)
        seen.add(cursor)
        page = read(cursor)
        need(isinstance(page, dict) and field in page and "next_cursor" in page
             and isinstance(page[field], list))
        for row in page[field]:
            identity = key(row)
            need(bool(identity))
            need(identity not in rows or rows[identity] == row)
            rows[identity] = deepcopy(row)
        cursor = page["next_cursor"]
        if cursor is None:
            return rows
        need(isinstance(cursor, str) and bool(cursor))
    raise Incomplete()


def assess_trial(record, read_inventory, read_history):
    result = {"verdict": "HOLD", "starts": None, "settings": deepcopy(record.get("settings", {})),
              "usage": record.get("usage"), "duration": record.get("duration"), "timing": [], "warnings": []}
    try:
        r = record
        clocks = ClockChecks(r, result["timing"])
        need(all(r.get(k) for k in ("workflow", "configuration", "authorization", "revision", "request_key", "challenge")))
        need(r["workflow"] == "s0.2")
        need(all(r.get(k) == [] for k in ("interventions", "capture_errors", "history_errors")))
        start, end = timestamp(r["measured_start"]), timestamp(r["measured_end"])
        need(start < end)
        correlation = r["correlation"]
        need(all(correlation.get(k) for k in ("issue", "attempt", "command", "assignment", "session", "daemon", "thread", "turn")))
        settings = r["settings"]
        need(settings["requested_model"] == MODEL and settings["requested_effort"] == "high"
             and settings["catalog_supported"] is True and settings["reroutes"] == [])
        need(settings["runtime_model"] in (None, MODEL) and settings["runtime_effort"] in (None, "high"))
        need(set(r["negative_starts"]) >= {"replay", "conflict", "invalid", "expired"})
        need(all(type(v) is int and v == 0 for v in r["negative_starts"].values()))
        chat = r["chatgpt"]
        need(chat["source"] == "ChatGPT" and chat["oauth"] is True and chat["request_key"] == r["request_key"]
             and chat["command"] == correlation["command"] and chat["attempt"] == correlation["attempt"])
        need(start <= timestamp(chat["start_time"]) < timestamp(chat["status_time"]) <= end)

        events = {}
        for event in r["events"]:
            need(all(event.get(k) is not None for k in ("id", "source", "category", "severity", "time", "type", "payload")))
            need(event["id"] not in events or event == events[event["id"]])
            events[event["id"]] = event
        kinds = [("authorized", "service", "authorization"), ("pending", "service", "execution"),
                 ("claimed", "service", "execution"), ("dispatch", "daemon", "execution"),
                 ("started", "runtime", "execution"), ("terminal", "runtime", "execution"),
                 ("idle", "runtime", "session"), ("persisted", "service", "execution")]
        required = {}
        for kind, source, category in kinds:
            candidates = [e for e in events.values() if e["type"] == kind]
            need(len(candidates) == 1)
            event = candidates[0]
            need(event["source"] == source and event["category"] == category and event["severity"] == "Info")
            need(all(event.get(k) == v for k, v in correlation.items() if k not in ("thread", "turn")))
            for key in ("thread", "turn"):
                if source == "runtime" or key in event:
                    need(event.get(key) == correlation[key])
            when = timestamp(event["time"])
            required[kind] = event
        claimed, dispatched = required["claimed"], required["dispatch"]
        receipt_proof = None
        ack = dispatched["payload"].get("claim_ack")
        if clocks.sources is not None:
            supplied = clocks.sources.get("claim_ack")
            need(supplied is not None and (ack is None or ack == supplied), "missing_or_conflicting_claim_receipt")
            ack = supplied
        if ack is not None:
            need(ack["accepted"] is True and ack["event"] == claimed["id"]
                 and all(ack[k] == correlation[k] for k in ("command", "assignment")))
            need(isinstance(ack["clock"], str) and ack["clock"])
            if clocks.sources is not None:
                need(ack["clock"] == clocks.sources["clocks"]["daemon"])
            need({"service_time", "sent_at", "received_at"} <= set(ack), "incomplete_claim_round_trip")
            need(timestamp(ack["received_at"]) <= dispatched["time"], "dispatch_before_receipt")
            need(timestamp(ack["service_time"]) == claimed["time"], "conflicting_claim_time")
            need(timestamp(ack["sent_at"]) <= ack["received_at"], "receipt_before_send")
            receipt_proof = "authenticated_claim_round_trip_and_correlated_status_history"
            need(clocks.ordered(ack["sent_at"], claimed["time"], "daemon", "service",
                                "claim_send", proof=receipt_proof), "claim_before_send")
            need(clocks.ordered(claimed["time"], ack["received_at"], "service", "daemon",
                                "claim_receipt", proof=receipt_proof), "claim_after_receipt")
            clocks.diagnostics[-1]["round_trip_seconds"] = float(seconds(ack["received_at"]) - seconds(ack["sent_at"]))
        for event in required.values():
            need(clocks.ordered(chat["start_time"], event["time"], "founder", event["source"], "window_start", proof=receipt_proof)
                 and clocks.ordered(event["time"], chat["status_time"], event["source"], "founder", "window_end", proof=receipt_proof))
        for first, second in zip(("authorized", "pending", "claimed", "dispatch"),
                                 ("pending", "claimed", "dispatch", "started")):
            a, b = required[first], required[second]
            need(clocks.ordered(a["time"], b["time"], a["source"], b["source"], first + "_" + second, proof=receipt_proof))
        # Native idle can precede terminal; both must be observed before settlement.
        need(required["started"]["time"] <= min(required[k]["time"] for k in ("terminal", "idle")))
        need(clocks.ordered(max(required[k]["time"] for k in ("terminal", "idle")),
                            required["persisted"]["time"], "runtime", "service", "settlement_persisted", proof=receipt_proof))
        dispatch = required["dispatch"]["payload"]
        need(dispatch.get("role") == "QA" and dispatch.get("model") == MODEL and dispatch.get("effort") == "high")
        for event in events.values():
            payload = event["payload"]
            need(isinstance(payload, dict) and payload.get("error") is None)
            need(event["type"] not in ("error", "rerouted", "capture_error"))
            need(payload.get("model") in (None, MODEL) and payload.get("effort") in (None, "high"))
        terminal = required["terminal"]["payload"]
        need(terminal["state"] == "completed" and terminal["challenge"] == r["challenge"])
        need(isinstance(terminal["output"], str) and r["challenge"] in terminal["output"])
        for metric in ("usage", "duration"):
            supplied = terminal.get(metric)
            if result[metric] is None:
                result[metric] = supplied
            elif supplied is not None:
                need(result[metric] == supplied)
        status = r["status"]
        need(status["state"] == "Succeeded" and status["persisted"] is True and status["fresh"] is True)
        need(all(status.get(k) == v for k, v in correlation.items()))
        need(status["result"] == terminal["output"])
        need(required["persisted"]["time"] == timestamp(status["updated_at"]))
        need(timestamp(status["observed_at"]) == chat["status_time"] <= end)
        need(clocks.ordered(status["updated_at"], status["observed_at"], "service", "founder", "status_response", proof=receipt_proof))

        inventories = {phase: pages(lambda c, p=phase: read_inventory(p, c), "threads", lambda row: row)
                       for phase in ("before", "after")}
        before, after = inventories["before"], inventories["after"]
        need(set(before) <= set(after))
        histories = {}
        for phase, threads in inventories.items():
            for thread in threads:
                need(isinstance(thread, str) and bool(thread))
                rows = pages(lambda c, p=phase, t=thread: read_history(p, t, c), "turns", lambda row: row["turn"])
                for row in rows.values():
                    need(row["thread"] == thread and isinstance(row["started"], bool))
                    need(row.get("error") is None and row.get("willRetry") in (None, False))
                    need(row.get("model") in (None, MODEL) and row.get("effort") in (None, "high"))
                histories[(phase, thread)] = rows
        new_starts = {}
        for thread in after:
            prior = histories.get(("before", thread), {})
            current = histories[("after", thread)]
            need(set(prior) <= set(current))
            for turn, row in prior.items():
                need(current[turn] == row)
            for turn, row in current.items():
                if turn not in prior:
                    # Installed native history timestamps have whole-second precision.
                    native_clock = clocks.native_clock(native_local=True)
                    native_when = seconds(timestamp(row["started_at"])) - clocks.shift(native_clock) + clocks.shift("founder")
                    if clocks.comparable("founder", native_clock) or receipt_proof is None:
                        need(seconds(start) - 1 < native_when <= seconds(end))
                    else:
                        need(clocks.ordered(start - 1, row["started_at"], "founder", native_clock, "history_window_start", proof=receipt_proof)
                             and clocks.ordered(row["started_at"], end, native_clock, "founder", "history_window_end", proof=receipt_proof))
                    if row["started"]:
                        new_starts[(thread, turn)] = row
        result["starts"] = len(new_starts)
        need(set(new_starts) == {(correlation["thread"], correlation["turn"])})
        native = next(iter(new_starts.values()))
        need(native["terminal"] == "completed"
             and clocks.native_start(native["started_at"], required["started"], native_local=True, proof=receipt_proof))
        if "dispatch_threads" in r:
            need(set(r["dispatch_threads"]) <= set(after))
        result["verdict"] = "PASS"
        result["warnings"] = clocks.warnings()
    except Incomplete as exc:
        result["hold_reason"] = str(exc)
    except Exception:
        # A missing page, malformed record or incomplete independent observer is HOLD.
        # Never leak raw evidence through exceptions or infer missing starts as zero.
        pass
    return result
