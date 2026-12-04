# LangGraph Multi-Agent System

A small, complete multi-agent writing system built with
[LangGraph](https://github.com/langchain-ai/langgraph). A **supervisor**
routes one task between three worker agents that share a single typed
state:

- **Researcher** — gathers the points the brief must cover
- **Writer** — drafts the brief, and revises it when sent back
- **Reviewer** — critiques the draft and either approves it or sends it
  back for exactly one revision

The system runs **fully offline** with a deterministic, rule based
"offline brain", so the demo works with zero API keys and produces the
same output on every machine. If you set `GEMINI_API_KEY`, a
Gemini-backed brain takes over research and drafting automatically.

## How it works

The supervisor never writes content. After every step it reads the
shared state and picks the next agent: no research yet means the
Researcher runs; research without a draft means the Writer runs; an
unreviewed draft goes to the Reviewer; a rejected draft goes back to
the Writer for one revision; an approved draft (or a draft that has
used its revision) finishes the run. Every worker returns to the
supervisor, so all routing lives in one place.

```mermaid
flowchart TD
    A[START] --> S[Supervisor]
    S -->|no research yet| R[Researcher]
    S -->|research, no draft| W[Writer]
    S -->|draft awaiting review| V[Reviewer]
    R --> S
    W --> S
    V -->|rejected, revision left| S
    V -->|approved| S
    S -->|approved or revisions used up| E[END]
```

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python -m agents.run "Write a short brief on why caching matters"
```

No API key is needed. To use Gemini instead of the offline brain:

```bash
export GEMINI_API_KEY=your-key-here
python -m agents.run "Write a short brief on database indexing"
```

## Sample output

Real output of the demo command above, offline brain, no API key:

```text
Task: Write a short brief on why caching matters
----------------------------------------------------------------------
[Supervisor] Routing to the researcher.
[Researcher] Gathered 6 research points on 'why caching matters' using the offline brain.
[Supervisor] Routing to the writer.
[Writer] Wrote the first draft of the brief.
[Supervisor] Routing to the reviewer.
[Reviewer] Sent the draft back. The draft is incomplete. It does not cover: The main benefits; Trade-offs and pitfalls; Real-world examples; Best practices. Expand the brief so every research point gets its own section, and close with a conclusion.
[Supervisor] Routing to the writer.
[Writer] Revised the draft (revision 1) in response to the Reviewer's feedback.
[Supervisor] Routing to the reviewer.
[Reviewer] Approved the draft. Approved. The brief covers every research point, reads clearly, and ends with a conclusion.
[Supervisor] Work is complete. Wrapping up.
----------------------------------------------------------------------
Final brief:

# Brief: Why caching matters

This brief explains why caching matters and how to approach it with clear eyes.

## The core idea
Why caching matters starts from a simple observation: the same work tends to be requested again and again, so keeping the result close at hand avoids doing that work twice.

## How it works in practice
In practice, why caching matters is applied in small, measurable steps: identify the repeated work, store or prepare its result once, and reuse it every time the same request shows up.

## The main benefits
The benefits of why caching matters are speed, lower cost, and a lighter load on the systems underneath, because repeated requests stop reaching the slowest part of the stack.

## Trade-offs and pitfalls
Why caching matters is not free: it adds moving parts, it can serve stale or inconsistent results if it is not maintained, and it needs a clear rule for when stored results are refreshed or thrown away.

## Real-world examples
Production systems rely on why caching matters every day, from web platforms serving millions of readers to internal tools where the same expensive query runs on every page load.

## Best practices
The teams that get why caching matters right start small, measure before and after, set explicit expiry rules, and monitor hit rates so the mechanism earns its complexity.

## Conclusion
Done well, why caching matters is a practical lever: it removes repeated work, protects the slowest parts of a system, and pays for itself as long as its rules stay simple and measured.
```

Notice the loop in the trace: the first draft covers only two research
points, the Reviewer rejects it and names what is missing, the Writer
revises once, and the Reviewer approves.

## Project structure

```text
langgraph-multi-agent-system/
├── agents/
│   ├── __init__.py      # package exports
│   ├── state.py         # the shared typed state (AgentState) and its factory
│   ├── brain.py         # offline brain, Gemini brain, topic extraction
│   ├── supervisor.py    # routing logic (decide_next) and the supervisor node
│   ├── workers.py       # researcher, writer, reviewer nodes
│   ├── graph.py         # LangGraph wiring: nodes, edges, conditional routing
│   └── run.py           # CLI entry point: python -m agents.run "..."
├── tests/
│   ├── conftest.py          # forces the offline brain in tests
│   ├── test_supervisor.py   # routing decision for every state shape
│   ├── test_review_loop.py  # approve path, revise path, full graph run
│   └── test_state_updates.py# per-agent state writes and the run log
├── requirements.txt
├── LICENSE
└── README.md
```

## Tests

```bash
python -m pytest
```

The suite covers the supervisor's routing decisions, both review
outcomes (approve and revise), the writer's revision behavior, and the
state and log the agents accumulate over a full run. All tests run
offline against the deterministic brain.

## Plugging in a real LLM

The agents never call a model directly; they call the small brain
interface in `agents/brain.py` (`research`, `write`, `review`).

- **Gemini** is already wired: set `GEMINI_API_KEY` and `GeminiBrain`
  handles research and drafting, with the deterministic coverage check
  kept for reviews and an offline fallback if a request fails.
- **Any other model**: implement the same three methods on a new class
  and return it from `get_brain()`. With LangChain chat models this is
  a few lines, for example wrapping `ChatOpenAI` or `ChatAnthropic` and
  calling `.invoke(prompt)` inside each method. The graph, the
  supervisor, and the tests do not change.

## License

MIT, Copyright (c) 2026 Aryanmouli Cherupalli. See [LICENSE](LICENSE).
