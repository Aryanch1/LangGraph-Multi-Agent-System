"""The supervisor.

The supervisor never writes content. After every step it looks at the
shared state and decides which agent runs next:

* no research yet            -> Researcher
* research but no draft      -> Writer
* draft not yet reviewed     -> Reviewer
* rejected, no revision used -> Writer (one revision allowed)
* approved, or out of revisions -> finish

``decide_next`` holds the pure routing logic so it can be unit tested
without running the graph.
"""

from __future__ import annotations

from agents.state import AgentState

MAX_REVISIONS = 1

FINISH = "FINISH"


def decide_next(state: AgentState) -> str:
    """Return the name of the next node, or FINISH when the work is done."""
    if not state.get("research_points"):
        return "researcher"
    if not state.get("draft"):
        return "writer"
    if state.get("approved"):
        return FINISH
    if state.get("last_review") == "":
        return "reviewer"
    if state.get("last_review") == "rejected":
        if state.get("revision_count", 0) < MAX_REVISIONS:
            return "writer"
        return FINISH
    return FINISH


def supervisor(state: AgentState) -> AgentState:
    """Graph node: record the routing decision in the state."""
    next_step = decide_next(state)
    if next_step == FINISH:
        note = "[Supervisor] Work is complete. Wrapping up."
    else:
        note = f"[Supervisor] Routing to the {next_step}."
    return {"next": next_step, "log": [note]}
