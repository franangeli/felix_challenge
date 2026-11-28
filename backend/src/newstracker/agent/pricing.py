"""Estimated LLM cost per run (ADR 0011). USD per 1M tokens, list prices as of 2026-11; an estimate only."""

from __future__ import annotations

PRICES_PER_M: dict[str, tuple[float, float]] = {
    # model: (input, output)
    "gemini-2.5-flash": (0.30, 2.50),
    "gemini-2.5-flash-lite": (0.10, 0.40),
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4.1-mini": (0.40, 1.60),
    "claude-haiku-4-5": (1.00, 5.00),
}


def estimate_cost(model: str | None, input_tokens: int | None, output_tokens: int | None) -> float | None:
    if not model or model not in PRICES_PER_M or (input_tokens is None and output_tokens is None):
        return None
    pin, pout = PRICES_PER_M[model]
    return round(((input_tokens or 0) * pin + (output_tokens or 0) * pout) / 1_000_000, 6)
