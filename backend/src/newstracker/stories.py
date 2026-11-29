"""Headline-level helpers shared by the API lists and the agent: repeated-story collapsing, source tiers.

Syndicated copies of one story reach NewsData with slightly different titles ("Google wants to rent
more computing capacity from SpaceX: Musk" / "Google Seeks Additional Computing Capacity From SpaceX,
Musk Says"). Lists collapse them so one story is shown once; storage keeps every copy (bronze/silver).
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from datetime import datetime, timedelta
from typing import Any, Literal

_SOURCE_SUFFIX = re.compile(r"\s+[-|–—]\s+[^-|–—]{2,60}$")
_STOP_WORDS = (
    "the and for from with more says said will its has have into over after about amid than this that what "
    "how why new are was were been not but you your can could would should just now"
)
_STOP = frozenset(_STOP_WORDS.split())
# Two titles are one story when most words of the shorter one appear in the longer one.
SAME_STORY_OVERLAP = 0.7
MIN_WORDS = 4
SAME_STORY_WINDOW = timedelta(hours=48)

SourceTier = Literal["own", "major", "mid", "long_tail"]
# NewsData `source_priority` is a popularity rank (1 = most read). Cut-offs picked from the stored
# sources: <= 5,000 holds CNBC, Washington Post, Financial Times, Benzinga, Insider; above 100,000 are
# small blogs and regional sites.
MAJOR_MAX_PRIORITY = 5_000
MID_MAX_PRIORITY = 100_000


def title_key(title: str | None) -> str:
    """Title without a trailing " - Source" / " | Source" and punctuation."""
    t = _SOURCE_SUFFIX.sub("", title or "")
    return re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()


def title_words(title: str | None) -> frozenset[str]:
    return frozenset(w for w in title_key(title).split() if len(w) >= 3 and w not in _STOP)


def same_story(a: frozenset[str], b: frozenset[str]) -> bool:
    if min(len(a), len(b)) < MIN_WORDS:
        return False
    return len(a & b) / min(len(a), len(b)) >= SAME_STORY_OVERLAP


def collapse_stories[T](
    rows: Iterable[T],
    title: Callable[[T], str | None],
    group: Callable[[T], Any] = lambda _: None,
    when: Callable[[T], datetime | None] = lambda _: None,
    fuzzy: Callable[[T], bool] = lambda _: True,
    limit: int | None = None,
) -> list[T]:
    """Keep the first row of each story (rows come in priority order, usually newest first).

    Exact title matches always collapse. Near-identical titles collapse only inside the same `group`
    (company) and within 48 h, and only for rows where `fuzzy` is true (fund filings share a template
    but are different filings).
    """
    seen_keys: set[str] = set()
    kept: dict[Any, list[tuple[frozenset[str], datetime | None]]] = {}
    out: list[T] = []
    for r in rows:
        key = title_key(title(r))
        if key and key in seen_keys:
            continue
        words = title_words(title(r))
        ts = when(r)
        if fuzzy(r) and words:
            near = kept.get(group(r), [])
            if any(
                same_story(words, w) and (ts is None or t is None or abs(ts - t) <= SAME_STORY_WINDOW)
                for w, t in near
            ):
                continue
        if key:
            seen_keys.add(key)
        if fuzzy(r):
            kept.setdefault(group(r), []).append((words, ts))
        out.append(r)
        if limit is not None and len(out) == limit:
            break
    return out


def source_tier(
    priority: int | None, source_name: str | None = None, company: str | None = None
) -> SourceTier | None:
    """`own` when the source is the company itself (the AWS blog about Amazon), else reach by priority."""
    if source_name and company and company.lower() in source_name.lower():
        return "own"
    if priority is None:
        return None
    if priority <= MAJOR_MAX_PRIORITY:
        return "major"
    if priority <= MID_MAX_PRIORITY:
        return "mid"
    return "long_tail"
