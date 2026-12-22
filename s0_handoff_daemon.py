"""REST-only S0 routing; imports no storage, GitHub or project-file interface."""

from copy import deepcopy
import time

from s0_daemon import UncertainDispatch


class HandoffRouter:
    def __init__(self, request, daemon_token, dispatch, clock=time.time):
        self.request, self.token, self.dispatch = request, daemon_token, dispatch
        self.clock = clock
        self.held = False

    def call(self, operation, data=None):
        response = self.request("POST", "/v1/handoffs/" + operation,
                                json=data or {}, bearer=self.token)
        if response["status"] >= 300:
            raise UncertainDispatch("handoff control refused; hold")
        return response["body"]

    def hold(self):
        self.held = True
        try:
            self.call("hold")
        except Exception:
            pass

    def notification(self, comment_id):
        """The read-only Linear monitor supplies IDs, never generated task text."""
        if self.held:
            return
        try:
            response = self.request("POST", "/v1/handoffs/claim", json={"comment": comment_id},
                                    bearer=self.token)
            if response["status"] >= 500 or response["body"].get("reason", "").endswith("hold"):
                self.hold()
            return response["body"]
        except Exception:
            self.hold()

    def dispatch_ready(self):
        if self.held:
            return
        try:
            reserved = self.call("reserve")
            received_at = self.clock()
            intent = reserved["intent"]
            if intent is None:
                return
            # The service committed a one-sender reservation before returning.
            # Any uncertainty leaves it consumed, including across new daemons.
            outgoing = deepcopy(intent)
            outgoing["reservation_receipt"] = {"intent": intent["id"], "assignment": intent["assignment"],
                "service_time": intent["reserved_at"], "received_at": received_at,
                "predecessor": deepcopy(reserved.get("predecessor_receipt"))}
            receipt = self.dispatch(outgoing)
            self.call("launched", {"intent": intent["id"], "receipt": receipt})
            return {"intent": intent, "receipt": receipt}
        except Exception:
            self.hold()

    def settled(self, assignment, thread, turn, terminal, idle):
        if self.held:
            return
        try:
            return self.call("settle", {"assignment": assignment, "thread": thread, "turn": turn,
                                        "terminal": terminal, "idle": idle})
        except Exception:
            self.hold()
