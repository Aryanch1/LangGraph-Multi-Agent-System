"""The three worker agents.

Each worker is a plain function that takes the shared state, does one
job, and returns the fields it changed. LangGraph merges those changes
back into the state and moves on to the next node.
"""

from __future__ import annotations

from agents.brain import extract_topic, get_brain
from agents.state import AgentState


def researcher(state: AgentState) -> AgentState:
    """Gather the points the brief must cover."""
    brain = get_brain()
    topic = state.get("topic") or extract_topic(state.get("task", ""))
    points = brain.research(topic)
    return {
        "topic": topic,
        "research_points": points,
        "log": [
            f"[Researcher] Gathered {len(points)} research points on "
            f"'{topic}' using the {brain.name} brain."
        ],
    }


def writer(state: AgentState) -> AgentState:
    """Draft the brief, or revise it when the Reviewer sent it back."""
    brain = get_brain()
    revising = state.get("last_review") == "rejected"
    revision_count = (state.get("revision_count", 0) + 1) if revising else 0
    draft = brain.write(
        topic=state.get("topic", ""),
        points=state.get("research_points", []),
        feedback=state.get("feedback", "") if revising else "",
        revision_count=revision_count,
    )
    if revising:
        note = (
            f"[Writer] Revised the draft (revision {revision_count}) "
            f"in response to the Reviewer's feedback."
        )
    else:
        note = "[Writer] Wrote the first draft of the brief."
    return {
        "draft": draft,
        "revision_count": revision_count,
        "last_review": "",
        "log": [note],
    }


def reviewer(state: AgentState) -> AgentState:
    """Critique the draft and approve it or send it back once."""
    brain = get_brain()
    approved, feedback = brain.review(
        topic=state.get("topic", ""),
        points=state.get("research_points", []),
        draft=state.get("draft", ""),
    )
    if approved:
        note = f"[Reviewer] Approved the draft. {feedback}"
    else:
        note = f"[Reviewer] Sent the draft back. {feedback}"
    return {
        "approved": approved,
        "feedback": feedback,
        "last_review": "approved" if approved else "rejected",
        "log": [note],
    }
