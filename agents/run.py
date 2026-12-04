"""Command line entry point.

Usage:
    python -m agents.run "Write a short brief on why caching matters"

Streams the run step by step so you can watch the supervisor route the
task between the Researcher, the Writer, and the Reviewer, then prints
the final brief.
"""

from __future__ import annotations

import sys

from agents.graph import build_graph
from agents.state import initial_state

DEFAULT_TASK = "Write a short brief on why caching matters"


def run(task: str) -> dict:
    """Run the graph for one task, printing each step as it happens."""
    app = build_graph()
    print(f"Task: {task}")
    print("-" * 70)
    final_state: dict = {}
    for chunk in app.stream(initial_state(task), stream_mode="updates"):
        for node, update in chunk.items():
            if not update:
                continue
            final_state.update(update)
            for line in update.get("log", []):
                print(line)
    print("-" * 70)
    print("Final brief:")
    print()
    print(final_state.get("draft", "").strip())
    return final_state


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    task = " ".join(args).strip() or DEFAULT_TASK
    run(task)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
