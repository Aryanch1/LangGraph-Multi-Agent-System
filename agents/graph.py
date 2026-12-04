"""Wire the agents into a LangGraph state graph.

Flow:

    START -> supervisor -> researcher -> supervisor
                        -> writer     -> supervisor
                        -> reviewer   -> supervisor
                        -> END        (when the supervisor says FINISH)

Every worker returns to the supervisor, and the supervisor's conditional
edge picks the next worker from the ``next`` field it wrote into the
state.
"""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from agents.state import AgentState
from agents.supervisor import FINISH, supervisor
from agents.workers import researcher, reviewer, writer


def _route(state: AgentState) -> str:
    """Conditional edge: follow the supervisor's decision."""
    return state.get("next") or FINISH


def build_graph():
    """Build and compile the multi-agent graph."""
    graph = StateGraph(AgentState)
    graph.add_node("supervisor", supervisor)
    graph.add_node("researcher", researcher)
    graph.add_node("writer", writer)
    graph.add_node("reviewer", reviewer)

    graph.add_edge(START, "supervisor")
    graph.add_conditional_edges(
        "supervisor",
        _route,
        {
            "researcher": "researcher",
            "writer": "writer",
            "reviewer": "reviewer",
            FINISH: END,
        },
    )
    for worker in ("researcher", "writer", "reviewer"):
        graph.add_edge(worker, "supervisor")

    return graph.compile()
