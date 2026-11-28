"""Pluggable chat model (ADR 0006): OpenAI, Anthropic or Gemini selected by config."""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass

from newstracker.agent.schemas import Digest
from newstracker.config import Settings


@dataclass
class LLMResult:
    digest: Digest
    input_tokens: int | None
    output_tokens: int | None
    latency_ms: int
    raw: str | None = None  # model output as text, for the trace (ADR 0011)


SummarizeFn = Callable[..., LLMResult]  # (prompt) or (prompt, params=AgentParams)


def build_chat_model(settings: Settings, model: str | None = None, temperature: float = 0.0):
    provider, key = settings.llm_provider, settings.llm_api_key
    model = model or settings.resolved_llm_model
    if provider == "openai":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(model=model, api_key=key, temperature=temperature, timeout=60, max_retries=2)
    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(
            model=model, api_key=key, temperature=temperature, timeout=60, max_retries=2, max_tokens=2048
        )
    if provider == "google":
        from langchain_google_genai import ChatGoogleGenerativeAI

        # Gemini 2.5 "thinks" by default: ~4k hidden tokens and ~20 s per digest. A cited summary of
        # given articles does not need it (measured: 22.9 s -> 1.2 s).
        return ChatGoogleGenerativeAI(
            model=model, google_api_key=key, temperature=temperature, max_retries=2, thinking_budget=0
        )
    raise ValueError(f"no chat model for provider {provider!r}")


def structured_summarizer(settings: Settings) -> SummarizeFn | None:
    """Returns a prompt -> Digest function, or None for the extractive (keyless) mode."""
    if settings.llm_provider == "none":
        return None
    runnables: dict[tuple[str | None, float], object] = {}

    def summarize(prompt: str, params=None) -> LLMResult:
        # One client per (model, temperature): params come from the active registry version (ADR 0011).
        key = (getattr(params, "model", None), float(getattr(params, "temperature", 0.0)))
        if key not in runnables:
            runnables[key] = build_chat_model(settings, key[0], key[1]).with_structured_output(
                Digest, include_raw=True
            )
        start = time.perf_counter()
        out = runnables[key].invoke(prompt)
        latency = int((time.perf_counter() - start) * 1000)
        if out.get("parsing_error") or out.get("parsed") is None:
            raise ValueError(f"LLM returned unparseable output: {out.get('parsing_error')}")
        raw_msg = out.get("raw")
        usage = getattr(raw_msg, "usage_metadata", None) or {}
        return LLMResult(
            out["parsed"], usage.get("input_tokens"), usage.get("output_tokens"), latency, _raw_text(raw_msg)
        )

    return summarize


def _raw_text(message) -> str | None:
    """Text of the model reply: plain content, or the structured-output tool call arguments."""
    if message is None:
        return None
    content = getattr(message, "content", None)
    if isinstance(content, str) and content.strip():
        return content
    calls = getattr(message, "tool_calls", None) or []
    if calls:
        import json

        return json.dumps([c.get("args") for c in calls], ensure_ascii=False, indent=1)
    return str(content) if content else None
