"""The review loop: drafts get approved, or revised once and approved."""

from agents.brain import OfflineBrain
from agents.graph import build_graph
from agents.state import initial_state
from agents.workers import reviewer, writer


def test_reviewer_approves_a_complete_draft():
    brain = OfflineBrain()
    topic = "why caching matters"
    points = brain.research(topic)
    full_draft = brain.write(topic, points, feedback="", revision_count=1)
    result = reviewer(
        {
            "topic": topic,
            "research_points": points,
            "draft": full_draft,
            "last_review": "",
            "revision_count": 1,
        }
    )
    assert result["approved"] is True
    assert result["last_review"] == "approved"


def test_reviewer_rejects_an_incomplete_draft():
    brain = OfflineBrain()
    topic = "why caching matters"
    points = brain.research(topic)
    first_draft = brain.write(topic, points, feedback="", revision_count=0)
    result = reviewer(
        {
            "topic": topic,
            "research_points": points,
            "draft": first_draft,
            "last_review": "",
            "revision_count": 0,
        }
    )
    assert result["approved"] is False
    assert result["last_review"] == "rejected"
    assert "does not cover" in result["feedback"]


def test_writer_revision_covers_every_point():
    brain = OfflineBrain()
    topic = "why caching matters"
    points = brain.research(topic)
    state = {
        "topic": topic,
        "research_points": points,
        "draft": brain.write(topic, points, feedback="", revision_count=0),
        "feedback": "Expand the brief.",
        "last_review": "rejected",
        "revision_count": 0,
    }
    revised = writer(state)
    assert revised["revision_count"] == 1
    for point in points:
        assert f"## {point}" in revised["draft"]
    assert "## Conclusion" in revised["draft"]


def test_full_run_revises_once_then_approves():
    app = build_graph()
    final = app.invoke(initial_state("Write a short brief on why caching matters"))
    assert final["approved"] is True
    assert final["revision_count"] == 1
    assert final["topic"] == "why caching matters"
    for point in final["research_points"]:
        assert f"## {point}" in final["draft"]
