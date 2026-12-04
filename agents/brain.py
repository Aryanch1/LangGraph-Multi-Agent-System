"""The "brain" the agents think with.

Two implementations share one interface:

* ``OfflineBrain`` — deterministic, rule based generation built from the
  task text. It needs no API keys and no network, so the demo and the
  tests behave identically on every machine.
* ``GeminiBrain`` — used automatically when the ``GEMINI_API_KEY``
  environment variable is set. It asks Gemini for research points and
  draft text, and falls back to the offline rules whenever a request
  fails, so a run never dies because of the network.

``get_brain()`` picks the implementation based on the environment.
"""

from __future__ import annotations

import json
import os
import re
import urllib.request

# ---------------------------------------------------------------------------
# Topic extraction
# ---------------------------------------------------------------------------

_TASK_PREFIXES = (
    "write a short brief on",
    "write a brief on",
    "write an article on",
    "write about",
    "write a short brief",
    "write a brief",
    "write",
    "explain",
    "describe",
    "tell me about",
    "give me a brief on",
)


def extract_topic(task: str) -> str:
    """Pull the topic out of a free form task string.

    "Write a short brief on why caching matters" -> "why caching matters"
    """
    text = " ".join(task.strip().split())
    lowered = text.lower()
    for prefix in _TASK_PREFIXES:
        if lowered.startswith(prefix):
            text = text[len(prefix):].strip(" :,-")
            break
    text = text.rstrip(".!?")
    return text or "the requested topic"


# ---------------------------------------------------------------------------
# Offline brain
# ---------------------------------------------------------------------------

# One template per research angle. The angle label doubles as the section
# heading the Writer uses, which lets the Reviewer verify coverage by
# checking that every heading appears in the draft.
_RESEARCH_ANGLES = (
    (
        "The core idea",
        "{topic} starts from a simple observation: the same work tends to be "
        "requested again and again, so keeping the result close at hand avoids "
        "doing that work twice.",
    ),
    (
        "How it works in practice",
        "In practice, {topic} is applied in small, measurable steps: identify "
        "the repeated work, store or prepare its result once, and reuse it "
        "every time the same request shows up.",
    ),
    (
        "The main benefits",
        "The benefits of {topic} are speed, lower cost, and a lighter load on "
        "the systems underneath, because repeated requests stop reaching the "
        "slowest part of the stack.",
    ),
    (
        "Trade-offs and pitfalls",
        "{topic} is not free: it adds moving parts, it can serve stale or "
        "inconsistent results if it is not maintained, and it needs a clear "
        "rule for when stored results are refreshed or thrown away.",
    ),
    (
        "Real-world examples",
        "Production systems rely on {topic} every day, from web platforms "
        "serving millions of readers to internal tools where the same "
        "expensive query runs on every page load.",
    ),
    (
        "Best practices",
        "The teams that get {topic} right start small, measure before and "
        "after, set explicit expiry rules, and monitor hit rates so the "
        "mechanism earns its complexity.",
    ),
)


class OfflineBrain:
    """Deterministic rule based brain. Same input, same output, always."""

    name = "offline"

    def research(self, topic: str) -> list[str]:
        """Return the section headings the brief should cover."""
        return [angle for angle, _ in _RESEARCH_ANGLES]

    def write(self, topic: str, points: list[str], feedback: str,
              revision_count: int) -> str:
        """Draft the brief.

        A first draft intentionally covers only the first two research
        points, the way a quick first pass would. A revision answers the
        Reviewer's feedback, covers every point, and adds a conclusion.
        """
        title_topic = topic[0].upper() + topic[1:] if topic else topic
        lines = [f"# Brief: {title_topic}", ""]
        lines.append(
            f"This brief explains {topic} and how to approach it "
            f"with clear eyes."
        )
        lines.append("")
        covered = points if revision_count > 0 else points[:2]
        bodies = dict(_RESEARCH_ANGLES)
        for point in covered:
            lines.append(f"## {point}")
            body = bodies.get(point, f"{topic}: {point}.").format(topic=topic)
            lines.append(body[0].upper() + body[1:])
            lines.append("")
        if revision_count > 0:
            lines.append("## Conclusion")
            lines.append(
                f"Done well, {topic} is a practical lever: it removes repeated "
                f"work, protects the slowest parts of a system, and pays for "
                f"itself as long as its rules stay simple and measured."
            )
            lines.append("")
        return "\n".join(lines).strip() + "\n"

    def review(self, topic: str, points: list[str], draft: str) -> tuple[bool, str]:
        """Approve only when the draft covers every research point."""
        missing = [p for p in points if f"## {p}" not in draft]
        if missing:
            return False, (
                "The draft is incomplete. It does not cover: "
                + "; ".join(missing)
                + ". Expand the brief so every research point gets its own "
                "section, and close with a conclusion."
            )
        return True, (
            "Approved. The brief covers every research point, reads clearly, "
            "and ends with a conclusion."
        )


# ---------------------------------------------------------------------------
# Gemini brain (optional)
# ---------------------------------------------------------------------------

_GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "gemini-2.0-flash:generateContent?key={key}"
)


class GeminiBrain(OfflineBrain):
    """Gemini-backed brain, active when GEMINI_API_KEY is set.

    Research and drafting are delegated to Gemini; reviewing reuses the
    deterministic coverage check so the approve/revise loop stays
    predictable. Any network or parsing failure falls back to the
    offline rules.
    """

    name = "gemini"

    def __init__(self, api_key: str):
        self._api_key = api_key
        self._offline = OfflineBrain()

    def _generate(self, prompt: str) -> str:
        payload = json.dumps(
            {"contents": [{"parts": [{"text": prompt}]}]}
        ).encode("utf-8")
        request = urllib.request.Request(
            _GEMINI_URL.format(key=self._api_key),
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()

    def research(self, topic: str) -> list[str]:
        try:
            text = self._generate(
                f"List exactly 6 short section headings for a brief on "
                f"'{topic}'. One heading per line, no numbering, no bullets."
            )
            points = [re.sub(r"^[-*\d.\s]+", "", line).strip()
                      for line in text.splitlines() if line.strip()]
            if len(points) >= 3:
                return points[:6]
        except Exception:
            pass
        return self._offline.research(topic)

    def write(self, topic: str, points: list[str], feedback: str,
              revision_count: int) -> str:
        covered = points if revision_count > 0 else points[:2]
        prompt = (
            f"Write a short brief on '{topic}'. Use these section headings "
            f"as markdown H2 sections, in order: {covered}. "
            f"Keep each section to 2-3 sentences."
        )
        if feedback:
            prompt += f" A reviewer said: {feedback} Address that feedback."
        if revision_count > 0:
            prompt += " End with an H2 section titled Conclusion."
        try:
            draft = self._generate(prompt)
            if draft:
                return draft.strip() + "\n"
        except Exception:
            pass
        return self._offline.write(topic, points, feedback, revision_count)


def get_brain():
    """Return the Gemini brain when a key is configured, else offline."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if api_key:
        return GeminiBrain(api_key)
    return OfflineBrain()
