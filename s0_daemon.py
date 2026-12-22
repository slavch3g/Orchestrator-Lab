"""Outbound-only S0 poller. No database, repository or tracker access."""

from copy import deepcopy
import json
import ssl
import threading
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPSHandler, HTTPRedirectHandler
from uuid import uuid4

from s0_contract import sanitize


class UncertainDispatch(RuntimeError):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise OSError("redirect refused")


class HTTPSControl:
    """TLS verification, fixed origin, no redirects and no retry middleware."""
    def __init__(self, base_url):
        parsed = urlsplit(base_url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.query or parsed.fragment:
            raise ValueError("approved HTTPS origin required")
        self.base = base_url.rstrip("/")
        self.opener = build_opener(NoRedirect(), HTTPSHandler(context=ssl.create_default_context()))

    def __call__(self, method, path, json=None, bearer=None, tls=True):
        if not path.startswith("/v1/") or ".." in path:
            raise ValueError("REST route required")
        raw = None if json is None else __import__("json").dumps(sanitize(json), allow_nan=False).encode()
        req = Request(self.base + path, data=raw, method=method,
                      headers={"Authorization": "Bearer " + bearer, "Content-Type": "application/json"})
        try:
            with self.opener.open(req, timeout=10) as response:
                return {"status": response.status, "body": __import__("json").loads(response.read(2 * 1024 * 1024))}
        except HTTPError as exc:
            return {"status": exc.code, "body": {"error": "control refused"}}


class Poller:
    def __init__(self, request, token, daemon, dispatch, clock=time.time):
        self.request, self.token, self.daemon = request, token, daemon
        self.dispatch, self.clock = dispatch, clock
        self.held = False
        self.last_heartbeat = None
        self.active = None
        self.heartbeat_wait = lambda stopped, seconds: stopped.wait(seconds)

    def call(self, method, path, body=None):
        response = self.request(method, path, json=body, bearer=self.token)
        if response["status"] >= 300:
            raise UncertainDispatch("control refused; hold")
        return response["body"]

    def emit(self, command, kind, payload):
        event = {**{k: command[k] for k in ("command", "attempt", "assignment", "session", "issue")},
                 "id": str(uuid4()), "time": self.clock(), "source": "daemon", "category": "execution",
                 "severity": "Info", "type": kind, "daemon": self.daemon, "payload": payload}
        self.call("POST", "/v1/events", {"events": [sanitize(event)]})

    def runtime_event(self, event):
        if self.active is None or any(event.get(k) != self.active[k]
                                      for k in ("issue", "command", "attempt", "assignment", "session", "daemon")):
            raise UncertainDispatch("runtime event correlation conflict")
        self.call("POST", "/v1/events", {"events": [sanitize({**event, "id": str(uuid4())})]})

    def heartbeat(self):
        self.call("POST", "/v1/daemons/heartbeat", {"daemon": self.daemon})
        self.last_heartbeat = self.clock()

    def active_heartbeats(self, stopped):
        # This thread reports health only; role dispatch stays on the calling
        # thread. Failure holds future work while the current turn may finish.
        try:
            while not stopped.is_set():
                # Claim/dispatch setup may already have consumed part of the
                # heartbeat interval; do not restart its deadline at turn start.
                remaining = max(0, min(15, 15 - (self.clock() - self.last_heartbeat)))
                if self.heartbeat_wait(stopped, remaining):
                    return
                self.heartbeat()
        except Exception:
            self.held = True

    def dispatch_with_health(self, command):
        stopped = threading.Event()
        worker = threading.Thread(target=self.active_heartbeats, args=(stopped,), daemon=True)
        worker.start()
        try:
            if self.held:
                raise UncertainDispatch("connectivity lost before dispatch")
            return self.dispatch(deepcopy(command))
        finally:
            stopped.set()
            worker.join()

    def poll_once(self, deliveries=None):
        if self.held:
            return
        try:
            now = self.clock()
            if self.last_heartbeat is None or now - self.last_heartbeat >= 15:
                self.heartbeat()
            commands = self.call("GET", "/v1/commands/pending")["commands"] if deliveries is None else deliveries
            for command_id in commands:
                if self.held:
                    break
                sent_at = self.clock()
                accepted = self.call("POST", "/v1/commands/" + command_id + "/accept", {"daemon": self.daemon})
                received_at = self.clock()
                if accepted.get("accepted") is not True:
                    continue
                command = accepted["command"]
                self.active = command
                payload = {"role": command["role"], "model": command["model"], "effort": command["effort"]}
                if accepted.get("claim_event"):
                    payload["claim_ack"] = {"event": accepted["claim_event"], "accepted": True,
                        "command": command["command"], "assignment": command["assignment"],
                        "sent_at": sent_at, "received_at": received_at, "clock": "daemon-wall",
                        "service_time": accepted["claim_time"]}
                self.emit(command, "dispatch", payload)
                try:
                    result = self.dispatch_with_health(command)
                except Exception:
                    # The callback could have started before losing its result.
                    # Never redispatch, even on a later call or after renewed health.
                    self.held = True
                    self.call("POST", "/v1/commands/" + command_id + "/result",
                              {"daemon": self.daemon, "claim_token": accepted["claim_token"],
                               "state": "Failed", "result": {"uncertain": True}})
                    raise UncertainDispatch("runtime outcome uncertain; hold") from None
                self.call("POST", "/v1/commands/" + command_id + "/result",
                          {"daemon": self.daemon, "claim_token": accepted["claim_token"],
                           "state": "Succeeded", "result": sanitize(result)})
                self.active = None
        except Exception:
            self.held = True
            # Health/reporting may be restored externally; this poller remains held.
            # Persisted Running/Failed also prevents another process from reissuing.
            return

    def run(self, stop):
        while not stop.is_set() and not self.held:
            self.poll_once()
            stop.wait(2)
