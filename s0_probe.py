"""One separately authorized self-finishing QA read using the inherited adapter.

This module sends nothing until an approved caller invokes the probe. It does
not initialize delivery roles, recover a failed turn or retry uncertain work.
"""

from copy import deepcopy
import json
import time

from s0_client import model_page
from s0_contract import MODEL, ROLE_PAIRS, guarded_start, require, sanitize
from s0_evidence import pages

SOURCE_KINDS = ["cli", "vscode", "exec", "appServer", "subAgent", "subAgentReview",
                "subAgentCompact", "subAgentThreadSpawn", "subAgentOther", "unknown"]


class IndependentHistory:
    """Use a separate read observer; capture BEFORE before any actual dispatch.

    Complete listings include every source and both archive states. Explicit
    attachment queries recursively discover threads hidden by ordinary lists.
    Supplied attached roots/dispatch registry must belong to the isolated trial.
    """
    def __init__(self, rpc, isolated_cwd, attached_roots=()):
        self.rpc, self.cwd = rpc, isolated_cwd
        self.roots = set(attached_roots)
        self.inventories, self.histories = {}, {}

    def inventory(self):
        threads = set()

        def listing(archived, parent=None):
            def read(cursor):
                params = {"cwd": self.cwd, "archived": archived, "sourceKinds": SOURCE_KINDS,
                          "modelProviders": [], "cursor": cursor, "limit": 100, "sortDirection": "asc"}
                if parent is not None:
                    params["attachedToThreadId"] = parent
                data = self.rpc.call("thread/list", params)
                require(all(row.get("cwd") == self.cwd for row in data["data"]), "foreign trial scope")
                return {"threads": [row["id"] for row in data["data"]], "next_cursor": data["nextCursor"]}
            return pages(read, "threads", lambda row: row)

        for archived in (False, True):
            threads.update(listing(archived))
        todo, visited = set(threads) | self.roots, set()
        while todo:
            require(len(visited) < 1000, "inventory scope incomplete")
            parent = todo.pop()
            if parent in visited:
                continue
            visited.add(parent)
            for archived in (False, True):
                found = set(listing(archived, parent))
                threads.update(found)
                todo.update(found - visited)
        # Attached roots supplied by an authorized observer must be independently
        # visible too; never turn a dispatch registry into fabricated inventory.
        require(self.roots <= threads, "attached root visibility missing")
        return threads

    def capture(self, phase, dispatch_threads=()):
        require(phase in ("before", "after") and phase not in self.inventories, "snapshot phase")
        threads = self.inventory()
        require(set(dispatch_threads) <= threads, "dispatch thread invisible")
        self.inventories[phase] = {"threads": sorted(threads), "next_cursor": None}
        for thread in sorted(threads):
            def read(cursor):
                data = self.rpc.call("thread/turns/list", {"threadId": thread, "cursor": cursor,
                    "limit": 100, "sortDirection": "asc", "itemsView": "notLoaded"})
                rows = [{"thread": thread, "turn": row["id"], "started": row.get("startedAt") is not None,
                         "started_at": row.get("startedAt"), "terminal": row["status"],
                         "model": None, "effort": None, "error": row.get("error"),
                         "duration": None if row.get("durationMs") is None else row["durationMs"] / 1000}
                        for row in data["data"]]
                self.histories[(phase, thread, cursor)] = {"turns": rows, "next_cursor": data["nextCursor"]}
                return self.histories[(phase, thread, cursor)]
            pages(read, "turns", lambda row: row["turn"])

    def read_inventory(self, phase, cursor):
        require(cursor is None, "unknown snapshot page")
        return deepcopy(self.inventories[phase])

    def read_history(self, phase, thread, cursor):
        return deepcopy(self.histories[(phase, thread, cursor)])


class ReadProbe:
    def __init__(self, rpc, facts, *, authority, scope, private_cwd, references, emit, clock=time.time):
        require(isinstance(authority, dict) and authority.get("explicit_trial") is True
                and authority.get("issue") == "LLM-142" and authority.get("revision")
                and authority.get("permission_digest") == scope["permission_digest"]
                and authority.get("schema_sha256") and authority.get("reference")
                and rpc.authority == authority, "separate live trial authority required")
        require(set(references) == {"issue", "role", "fixture"}
                and all(isinstance(v, str) and v for v in references.values()), "approved immutable references required")
        require(facts.get("account_mode") == "chatgpt" and facts.get("ordinary_usage_allowed") is True,
                "included allowance only")
        self.rpc, self.facts, self.scope = rpc, facts, deepcopy(scope)
        self.cwd, self.references, self.emit, self.clock = private_cwd, deepcopy(references), emit, clock
        self.used, self.thread, self.turn = False, None, None
        self.command, self.terminal, self.output, self.usage = None, None, None, None
        self.idle, self.reads, self.seen = False, set(), {}
        self.started = False
        self.runtime_model, self.runtime_effort = None, None

    def event(self, kind, payload):
        self.emit(sanitize({**{k: self.command[k] for k in ("issue", "command", "attempt", "assignment", "session", "daemon")},
                           "type": kind, "source": "runtime", "category": "session" if kind == "idle" else "usage" if kind == "usage" else "execution",
                           "severity": "Info", "time": self.clock(), "thread": self.thread,
                           "turn": self.turn, "payload": payload}))

    def __call__(self, command):
        require(not self.used, "one prescribed start only")
        self.used = True  # A failed preflight or uncertain call never grants a retry.
        require(all(command.get(k) == self.scope[k] for k in
                    ("issue", "repo", "target", "permission_digest", "consent", "daemon")), "scope drift")
        require(command["role"] == "QA" and command["model"] == MODEL and command["effort"] == "high"
                and command["fixture"] == "readonly-inventory", "unapproved probe")
        self.command = deepcopy(command)
        self.rpc.handler = self.observe
        created = self.rpc.call("thread/start", {"model": MODEL, "allowProviderModelFallback": False,
            "cwd": self.cwd, "sandbox": "read-only", "approvalPolicy": "never", "ephemeral": False,
            "baseInstructions": "Read-only QA trial. Read issue, role and fixture via read_reference. "
            "Count fixture inventory items and return JSON with count and the supplied challenge. "
            "No agents, writes, shell, network, other tools or delivery authority.",
            "dynamicTools": [{"type": "function", "name": "read_reference", "description": "Read an immutable approved reference.",
                "inputSchema": {"type": "object", "properties": {"reference": {"enum": ["issue", "role", "fixture"]}},
                                "required": ["reference"], "additionalProperties": False}}]})
        require(self.thread in (None, created["thread"]["id"]), "thread conflict")
        self.thread = created["thread"]["id"]
        self.settings(created)
        request = {"role": "QA", "model": MODEL, "effort": "high", "thread": self.thread, "assignment": command["assignment"]}

        def dispatch(value):
            response = self.rpc.call("turn/start", {"threadId": self.thread, "model": value["model"], "effort": value["effort"],
                "input": [{"type": "text", "text": "Read the three assigned references. Return the inventory count and challenge: " + command["challenge"]}]})
            require(self.turn in (None, response["turn"]["id"]), "turn response conflict")
            self.settings(response["turn"])
            self.runtime_settings(response["turn"])
            self.turn = response["turn"]["id"]
        require(guarded_start(self.facts, lambda c: model_page(self.rpc, c), ROLE_PAIRS, request, dispatch), "supported explicit request required")
        deadline = time.monotonic() + 120
        while not (self.terminal and self.idle):
            remaining = deadline - time.monotonic()
            require(remaining > 0, "settlement observation missing; hold")
            self.rpc.pump(min(30, remaining))
        require(self.terminal["status"] == "completed" and self.terminal.get("error") is None
                and self.reads == set(self.references) and self.output, "complete harmless read required")
        fixture = json.loads(self.references["fixture"])
        require(type(self.output.get("count")) is int and self.output["count"] == len(fixture["inventory"])
                and self.output.get("challenge") == command["challenge"], "challenge/count mismatch")
        result = {"thread": self.thread, "turn": self.turn, "state": "completed",
                  "challenge": command["challenge"], "output": command["challenge"] + ": " + str(self.output["count"]),
                  "model": self.runtime_model, "effort": self.runtime_effort, "usage": self.usage,
                  "duration": None if self.terminal.get("durationMs") is None else self.terminal["durationMs"] / 1000}
        # Normalize terminal after both native signals so useful output/metrics
        # survive either notification order. Preserve native signals separately.
        self.event("terminal", result)
        return result

    def settings(self, value):
        require(value.get("model") in (None, MODEL)
                and value.get("reasoningEffort", value.get("effort")) in (None, "high"), "reported settings conflict")

    def runtime_settings(self, value):
        # Thread configuration never fills runtime-resolved turn fields.
        if value.get("model") is not None:
            self.runtime_model = value["model"]
        effort = value.get("reasoningEffort", value.get("effort"))
        if effort is not None:
            self.runtime_effort = effort

    def observe(self, frame):
        method, p = frame.get("method"), frame.get("params", {})
        if method == "thread/started":
            require(self.thread in (None, p["thread"]["id"]), "extra thread")
            self.thread = p["thread"]["id"]
            return
        if method == "error" or method == "model/rerouted":
            raise ValueError("native runtime error or reroute; hold")
        if "threadId" not in p:
            require("id" not in frame, "unapproved server request")
            return
        require(p["threadId"] == self.thread, "foreign runtime thread")
        native_turn = p.get("turnId") or p.get("turn", {}).get("id")
        if native_turn is not None:
            require(self.turn in (None, native_turn), "extra runtime turn")
        # Native correlation is stable before and after the start RPC response.
        # Only notifications lacking a turn ID (notably idle) use current context.
        key = (p["threadId"], native_turn or self.turn, json.dumps(frame, sort_keys=True))
        if "id" not in frame and key in self.seen:
            return
        self.seen[key] = True
        if method == "turn/started":
            require(not self.started, "extra start")
            self.started = True
            self.turn = p["turn"]["id"]
            self.settings(p["turn"])
            self.runtime_settings(p["turn"])
            self.event("started", {"model": p["turn"].get("model"), "effort": p["turn"].get("effort"),
                "native_started_at": p["turn"].get("createdAt", p["turn"].get("startedAt"))})
        elif method == "turn/completed":
            require(self.terminal in (None, p["turn"]), "terminal conflict")
            self.terminal = p["turn"]
            self.event("native_terminal", {"state": self.terminal["status"], "error": self.terminal.get("error")})
        elif method == "thread/status/changed" and p["status"]["type"] == "idle":
            if self.turn is not None:
                self.idle = True
                self.event("idle", {"active_turn": None})
        elif method == "thread/settings/updated":
            self.settings(p["threadSettings"])
        elif method == "thread/tokenUsage/updated":
            # Only the explicitly turn-correlated `last` breakdown is per-turn.
            require(native_turn == self.turn, "uncorrelated usage")
            self.usage = deepcopy(p["tokenUsage"]["last"])
            self.event("usage", {"usage": self.usage})
        elif method == "item/tool/call":
            require(p["tool"] == "read_reference" and p["turnId"] == self.turn, "unapproved tool")
            ref = p["arguments"]["reference"]
            require(ref in self.references, "unapproved reference")
            self.reads.add(ref)
            self.rpc.reply(frame["id"], {"success": True, "contentItems": [{"type": "inputText", "text": self.references[ref]}]})
        elif method == "item/completed" and p["item"]["type"] == "agentMessage":
            require(p["turnId"] == self.turn, "output correlation")
            self.output = json.loads(p["item"]["text"])
        elif "id" in frame:
            raise ValueError("unapproved server request")
