"""Incremental logic: which results are new, whether to keep paginating, the new watermark."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any


@dataclass(frozen=True)
class PageDecision:
    new_ids: list[str]
    keep_paging: bool
    watermark: datetime | None


def parse_pub_date(value: str | None) -> datetime | None:
    if not value:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S"):
        try:
            dt = datetime.strptime(value, fmt)
            return dt if dt.tzinfo else dt.replace(tzinfo=UTC)
        except ValueError:
            continue
    return None


def decide(
    results: list[dict[str, Any]],
    seen_ids: set[str],
    next_page: str | None,
    watermark: datetime | None,
) -> PageDecision:
    ids = [r["article_id"] for r in results if r.get("article_id")]
    new_ids = [i for i in ids if i not in seen_ids]
    dates = [d for d in (parse_pub_date(r.get("pubDate")) for r in results) if d]
    new_wm = (
        max([watermark, *dates], key=lambda d: d or datetime.min.replace(tzinfo=UTC)) if dates else watermark
    )
    # Results come newest first: the first already-seen id means the rest is old news.
    keep = bool(next_page) and len(ids) > 0 and len(new_ids) == len(ids)
    return PageDecision(new_ids=new_ids, keep_paging=keep, watermark=new_wm)
