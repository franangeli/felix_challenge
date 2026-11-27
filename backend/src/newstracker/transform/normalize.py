"""Turn a raw NewsData result into a clean silver record. Pure functions."""

from __future__ import annotations

import html
import re
from datetime import datetime
from typing import Any

from newstracker.ingest.incremental import parse_pub_date

PLACEHOLDER_RE = re.compile(r"ONLY AVAILABLE IN (PAID|CORPORATE|PROFESSIONAL)", re.IGNORECASE)
TAG_RE = re.compile(r"<[^>]+>")
SPACE_RE = re.compile(r"\s+")


def clean_text(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    if PLACEHOLDER_RE.search(value):
        return None
    text = SPACE_RE.sub(" ", TAG_RE.sub(" ", html.unescape(value))).strip()
    return text or None


def clean_list(value: Any) -> list[str] | None:
    if value is None or (isinstance(value, str) and PLACEHOLDER_RE.search(value)):
        return None
    items = value if isinstance(value, list) else [value]
    cleaned = [c for c in (clean_text(v) for v in items) if c]
    return cleaned or None


def norm_title(title: str | None) -> str | None:
    if not title:
        return None
    words = re.findall(r"[a-z0-9]+", title.lower())
    return " ".join(words) or None


def _int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def normalize(raw: dict[str, Any]) -> dict[str, Any]:
    title = clean_text(raw.get("title"))
    sentiment = clean_text(raw.get("sentiment"))
    stats = raw.get("sentiment_stats")
    pub: datetime | None = parse_pub_date(raw.get("pubDate"))
    return {
        "article_id": raw["article_id"],
        "title": title,
        "description": clean_text(raw.get("description")),
        "link": clean_text(raw.get("link")),
        "source_id": clean_text(raw.get("source_id")),
        "source_name": clean_text(raw.get("source_name")) or clean_text(raw.get("source_id")),
        "source_url": clean_text(raw.get("source_url")),
        "source_priority": _int(raw.get("source_priority")),
        "language": clean_text(raw.get("language")),
        "country": clean_list(raw.get("country")),
        "category": clean_list(raw.get("category")),
        "keywords": clean_list(raw.get("keywords")),
        "creator": clean_list(raw.get("creator")),
        "image_url": clean_text(raw.get("image_url")),
        "pub_date": pub,
        "newsdata_sentiment": sentiment.lower() if sentiment else None,
        "sentiment_stats": stats if isinstance(stats, dict) else None,
        "ai_tag": clean_list(raw.get("ai_tag")),
        "norm_title": norm_title(title),
    }
