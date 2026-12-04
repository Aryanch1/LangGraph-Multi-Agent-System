"""Shared state for the multi-agent system.

Every agent reads from and writes to this single typed dictionary, which
LangGraph passes from node to node. The ``log`` field uses an append
reducer so each agent can record what it did without overwriting the
entries of the others.
"""

from __future__ import annotations

import operator
from typing import Annotated, TypedDict


class AgentState(TypedDict, total=False):
    # The original user request, e.g. "Write a short brief on why caching matters".
    task: str
    # The topic extracted from the task, e.g. "why caching matters".
    topic: str
    # Points gathered by the Researcher.
    research_points: list[str]
    # The current draft produced by the Writer.
    draft: str
    # Latest critique written by the Reviewer (empty until the first review).
    feedback: str
    # Result of the latest review: "approved", "rejected", or "" if not reviewed yet.
    last_review: str
    # True once the Reviewer approves a draft.
    approved: bool
    # How many revisions the Writer has produced (the loop allows at most one).
    revision_count: int
    # Routing decision written by the Supervisor and read by the graph edges.
    next: str
    # Human readable trace of the run, appended by every agent.
    log: Annotated[list[str], operator.add]


def initial_state(task: str) -> AgentState:
    """Build a clean starting state for a new task."""
    return AgentState(
        task=task,
        topic="",
        research_points=[],
        draft="",
        feedback="",
        last_review="",
        approved=False,
        revision_count=0,
        next="",
        log=[],
    )
