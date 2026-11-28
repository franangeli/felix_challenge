"""Term matching shared by entity resolution, topic tagging and the agent router.

Short all-caps terms (tickers like GE, LIN, WELL, NEE) match case-sensitively so that
"well" or "lin" in ordinary text never count; everything else is case-insensitive.
"""

from __future__ import annotations

import re
from functools import lru_cache


def _is_case_sensitive(term: str) -> bool:
    letters = re.sub(r"[^A-Za-z]", "", term)
    return 0 < len(letters) <= 5 and letters.isupper()


@lru_cache(maxsize=4096)
def term_pattern(term: str) -> re.Pattern[str]:
    flags = 0 if _is_case_sensitive(term) else re.IGNORECASE
    escaped = re.escape(term).replace(r"\ ", r"\s+")
    return re.compile(rf"(?<![\w.]){escaped}(?![\w])", flags)


def find_terms(text: str, terms: list[str]) -> list[str]:
    if not text:
        return []
    return [t for t in terms if term_pattern(t).search(text)]


def count_mentions(text: str, terms: list[str]) -> int:
    """Non-overlapping mentions of any term ("Alphabet Inc" counts once, not as Alphabet + Alphabet Inc)."""
    if not text:
        return 0
    spans = sorted(m.span() for t in terms for m in term_pattern(t).finditer(text))
    count, end = 0, -1
    for start, stop in spans:
        if start >= end:
            count += 1
            end = stop
        else:
            end = max(end, stop)
    return count


def remove_terms(text: str, terms: list[str]) -> str:
    """Blank out spans of the given terms (used to neutralize exclusions before alias matching)."""
    for t in sorted(terms, key=len, reverse=True):
        text = term_pattern(t).sub(" ", text)
    return text
