"""Shared fixtures: force the deterministic offline brain in every test."""

import pytest


@pytest.fixture(autouse=True)
def offline_brain(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
