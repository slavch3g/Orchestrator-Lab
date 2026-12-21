"""One prescribed three-turn trial; transports/helpers are installed by its host."""

from concurrent.futures import ThreadPoolExecutor
import time

from s0_daemon import Poller
from s0_contract import require


class HandoffDriver:
    """No database, project-file, tracker-write or generated prompt access.

    `monitor` is the fixed fixture's independently paged read-only comment-ID
    feed. `competitors`, when authorized, are two independent HTTPS clients.
    Every other component is the same in clean and contested runs.
    """
    def __init__(self, *, router, runtime, request, daemon_token, daemon, monitor,
                 authority, competitors=(), clock=time.time):
        require(authority == runtime.rpc.authority and authority.get("explicit_trial") is True
                and authority.get("issue") == "LLM-143", "separate trial authority required")
        require(not competitors or (authority.get("scenario") == "contested" and len(competitors) == 2
                and competitors[0] is not competitors[1]
                and competitors[0].request is not competitors[1].request), "two independent authorized race clients required")
        self.router, self.runtime, self.monitor = router, runtime, monitor
        self.competitors, self.results, self.finished = competitors, [], False
        self.health = Poller(request, daemon_token, daemon, self.step, clock)

    def step(self, unused=None):
        launched = self.router.dispatch_ready()
        if self.router.held:
            raise ValueError("dispatch held")
        if launched is None:
            return None
        settled = self.runtime.pump_until_settled()
        response = self.router.settled(settled["assignment"], settled["thread"], settled["turn"],
                                       settled["terminal"], settled["idle"])
        require(response and response["accepted"] is True, "settlement registration failed")
        comments = settled["comments"]
        require(set(comments) <= set(self.monitor()), "registered comment absent from independent monitor")
        if self.competitors and launched["intent"]["role"] == "PLAN":
            require(len(comments) == 2 and len(set(comments)) == 2, "two genuine registered PLAN returns required")
            with ThreadPoolExecutor(max_workers=2) as pool:
                futures = [pool.submit(client.notification, identifier)
                           for client, identifier in zip(self.competitors, comments)]
                responses = [future.result(timeout=30) for future in futures]
            require(all(r is not None for r in responses) and sum(r.get("accepted") is True for r in responses) == 1,
                    "single winning claim required")
        else:
            require(len(comments) == 1, "one addressed handoff required")
            response = self.router.notification(comments[0])
            require(response and response.get("accepted") is True, "required handoff not accepted")
        self.results.append(settled)
        self.finished = len(self.results) == 3
        return settled

    def run(self, stop):
        try:
            while not stop.is_set() and not self.finished:
                self.health.heartbeat()
                self.health.dispatch_with_health(None)
                if not self.finished:
                    stop.wait(2)
            require(self.finished and not self.health.held and not self.router.held, "trial incomplete; hold")
            # Service state proves no fourth launch intent; independent before/
            # after history remains necessary to exclude orphan native starts.
            response = self.router.request("GET", "/v1/handoffs/status", bearer=self.router.token)
            require(response["status"] == 200 and response["body"]["active"] is None
                    and not response["body"]["held"] and len(response["body"]["launch_intents"]) == 3,
                    "final persisted state incomplete")
            return self.results
        except Exception:
            self.router.hold()
            raise
