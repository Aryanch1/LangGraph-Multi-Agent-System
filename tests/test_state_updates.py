"""State updates: each agent writes the fields it owns, and the log grows."""

from agents.brain import extract_topic
from agents.graph import build_graph
from agents.state import initial_state
from agents.workers import researcher


def test_extract_topic_strips_instruction_prefix():
    assert extract_topic("Write a short brief on why caching matters") == (
        "why caching matters"
    )
    assert extract_topic("Explain database indexing.") == "database indexing"


def test_researcher_populates_state():
    result = researcher(initial_state("Write a short brief on why caching matters"))
    assert result["topic"] == "why caching matters"
    assert len(result["research_points"]) == 6
    assert result["log"] and "Researcher" in result["log"][0]


def test_full_run_accumulates_a_log_of_every_step():
    app = build_graph()
    final = app.invoke(initial_state("Write a short brief on why caching matters"))
    log = final["log"]
    assert any("Researcher" in line for line in log)
    assert any("Wrote the first draft" in line for line in log)
    assert any("Sent the draft back" in line for line in log)
    assert any("Revised the draft" in line for line in log)
    assert any("Approved the draft" in line for line in log)
    assert any("Wrapping up" in line for line in log)


def test_state_after_run_has_all_fields_set():
    app = build_graph()
    final = app.invoke(initial_state("Write a short brief on database indexing"))
    assert final["topic"] == "database indexing"
    assert final["draft"].startswith("# Brief:")
    assert final["approved"] is True
    assert final["feedback"].startswith("Approved.")
