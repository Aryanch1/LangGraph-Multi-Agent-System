"""Supervisor routing decisions for every meaningful state shape."""

from agents.state import initial_state
from agents.supervisor import FINISH, decide_next


def test_routes_to_researcher_when_no_research():
    state = initial_state("Write a short brief on testing")
    assert decide_next(state) == "researcher"


def test_routes_to_writer_when_research_done_but_no_draft():
    state = initial_state("Write a short brief on testing")
    state["research_points"] = ["The core idea"]
    assert decide_next(state) == "writer"


def test_routes_to_reviewer_when_draft_not_yet_reviewed():
    state = initial_state("Write a short brief on testing")
    state["research_points"] = ["The core idea"]
    state["draft"] = "# Brief\n"
    assert decide_next(state) == "reviewer"


def test_rejected_draft_goes_back_to_writer_for_one_revision():
    state = initial_state("Write a short brief on testing")
    state["research_points"] = ["The core idea"]
    state["draft"] = "# Brief\n"
    state["last_review"] = "rejected"
    state["revision_count"] = 0
    assert decide_next(state) == "writer"


def test_rejected_draft_with_revision_used_up_finishes():
    state = initial_state("Write a short brief on testing")
    state["research_points"] = ["The core idea"]
    state["draft"] = "# Brief\n"
    state["last_review"] = "rejected"
    state["revision_count"] = 1
    assert decide_next(state) == FINISH


def test_approved_draft_finishes():
    state = initial_state("Write a short brief on testing")
    state["research_points"] = ["The core idea"]
    state["draft"] = "# Brief\n"
    state["last_review"] = "approved"
    state["approved"] = True
    assert decide_next(state) == FINISH
