"""Tone per article: NewsData sentiment when available (free plan includes it), else VADER."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

POSITIVE_AT = 0.05
NEGATIVE_AT = -0.05


@dataclass(frozen=True)
class Tone:
    label: str
    score: float  # -1..1
    source: str


@lru_cache
def _vader() -> SentimentIntensityAnalyzer:
    return SentimentIntensityAnalyzer()


def label_for(score: float) -> str:
    if score >= POSITIVE_AT:
        return "positive"
    if score <= NEGATIVE_AT:
        return "negative"
    return "neutral"


def _from_newsdata(sentiment: str | None, stats: dict[str, Any] | None) -> Tone | None:
    if sentiment not in ("positive", "negative", "neutral"):
        return None
    score = {"positive": 0.5, "neutral": 0.0, "negative": -0.5}[sentiment]
    if stats:
        try:
            pos, neg = float(stats.get("positive", 0)), float(stats.get("negative", 0))
            total = pos + neg + float(stats.get("neutral", 0))
            if total > 0:
                score = (pos - neg) / total
        except (TypeError, ValueError):
            pass
    return Tone(label=sentiment, score=round(score, 4), source="newsdata")


def compute_tone(
    title: str | None,
    description: str | None,
    newsdata_sentiment: str | None = None,
    sentiment_stats: dict[str, Any] | None = None,
) -> Tone:
    tone = _from_newsdata(newsdata_sentiment, sentiment_stats)
    if tone:
        return tone
    text = " ".join(p for p in (title, description) if p)
    score = _vader().polarity_scores(text)["compound"] if text else 0.0
    return Tone(label=label_for(score), score=round(score, 4), source="vader")
