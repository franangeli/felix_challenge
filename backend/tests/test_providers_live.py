"""One smoke test per LLM provider (ADR 0006). Skipped unless that provider's key is in the environment."""

import os

import pytest

from newstracker.agent.providers import structured_summarizer
from newstracker.config import Settings

CASES = [("openai", "OPENAI_API_KEY"), ("anthropic", "ANTHROPIC_API_KEY"), ("google", "GOOGLE_API_KEY")]


@pytest.mark.parametrize("provider, key", CASES)
def test_provider_structured_output(monkeypatch, provider, key):
    if not os.environ.get(key):
        pytest.skip(f"{key} not set")
    monkeypatch.setenv("LLM_PROVIDER", provider)
    fn = structured_summarizer(Settings())
    res = fn(
        "Summarize. Articles:\n[1] (2026-11-26, Wire) Nvidia beats earnings estimates.\n"
        "Use topics: earnings. Cite [1]."
    )
    assert res.digest.bullets and res.digest.bullets[0].citations == [1]
