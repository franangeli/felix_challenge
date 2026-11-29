"""Institutional holding filings (13F) detected from the headline.

Sites like MarketBeat publish one article per fund that changed its position ("Amazon.com, Inc. $AMZN
Shares Sold by M&G PLC"). They are real but low-value news: one filing among thousands. They get their
own topic (`holdings`) so the digest can group them into a single point and lists can hide them.
"""

from __future__ import annotations

import re
from typing import Literal

HOLDINGS_TOPIC = "holdings"

_CASHTAG = re.compile(r"\$[A-Z]{1,5}(?:\.[A-Z])?\b")
_NOUN = r"(?:shares|stock|stake|position|holdings)"
_BUY = r"purchased|acquired|bought|boosted|raised|increased|lifted|grown|upped|added"
_SELL = r"sold|reduced|decreased|lowered|lessened|trimmed|cut"
_BUY_VERB = r"buys|purchases|acquires|boosts|raises|increases|lifts|grows|ups|adds|takes|initiates|builds"
_SELL_VERB = r"sells|reduces|decreases|lowers|trims|cuts|lessens"
# "... $AMZN Shares Sold by X" / "... Stock Position Cut by X" / "X Sells 1,000 Shares of ..." / "X Cuts Stake"
_PASSIVE = re.compile(
    rf"\b{_NOUN}\b(?:\s+\w+){{0,2}}?\s+(?:newly\s+)?(?:(?P<buy>{_BUY})|(?P<sell>{_SELL}))\s+by\b", re.I
)
_ACTIVE = re.compile(
    rf"\b(?:(?P<buy>{_BUY_VERB})|(?P<sell>{_SELL_VERB}))\b(?:\s+(?:new\s+)?[\d,.]+)?(?:\s+\w+)?\s+{_NOUN}\b",
    re.I,
)
_FORM_13F = re.compile(r"\b(?:form\s+)?13F\b")
# Insider/ownership forms published as bare headlines ("Form 4 Amazon.com Inc For: 27 November").
_FORM_TITLE = re.compile(r"^\s*Form\s+(?:4|144|13[DG])\b", re.I)


def _match(title: str) -> re.Match[str] | None:
    return _PASSIVE.search(title) or _ACTIVE.search(title)


def is_filing(title: str | None, description: str | None = None) -> bool:
    """True for a fund's position change: a cashtag plus a buy/sell-shares phrase, or a 13F mention."""
    title = title or ""
    if _FORM_TITLE.search(title):
        return True
    if _CASHTAG.search(title) and _match(title):
        return True
    return bool(_FORM_13F.search(f"{title} {description or ''}"))


def filing_direction(title: str | None) -> Literal["buy", "sell"] | None:
    m = _match(title or "")
    if not m:
        return None
    return "buy" if m.group("buy") else "sell"
