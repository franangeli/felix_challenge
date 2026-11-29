# 0013. Fund filings, repeated stories and source tiers are handled at read time

- Status: accepted
- Date: 2026-11-28
- Refines: ADR 0003 (topic taxonomy), ADR 0009 (relevance rule)

## Context
A review of the app as the challenge reviewer would use it (docs/work/05-ux-review) found that the answer to "What has the news said about AMZN?" was mostly MarketBeat-style 13F headlines ("X LLC sold 19,734 shares of Amazon"), which the keyword taxonomy also tagged as earnings. The same story syndicated under slightly different titles filled lists and could land in two tone columns. Totals did not reconcile across pages, and a blog could be cited like a major outlet.

## Decision
- **Fund filings** get their own topic, `holdings`, assigned by headline pattern (cashtag + buy/sell-shares phrase, a 13F mention or a Form 4/144 title) in `enrich/filings.py`. A filing gets no other topic. Filings stay stored and counted as articles, but they are left out of tone, the highlight, the feed and the topic mix. The digest groups them into one deterministic point ("N funds reported position changes: X up, Y down"), and the LLM never sees them.
- **Stories**: lists and retrieval collapse exact title matches, plus near-identical titles of the same company within 48 h (word overlap >= 0.7, `stories.py`). Storage keeps every copy.
- **Source tier** comes from NewsData `source_priority`: up to 5,000 = major, above 100,000 = long tail, and `own` when the source is the company itself. The digest ranks the long tail after other news and shows the tier next to each source.
- **Shopping promotions** become a `consumer` topic and never count as M&A `deals`.
- **Tone**: the computed label is passed to the LLM so `tone_rationale` explains it instead of contradicting it.
- **`newstracker retag`** (`make retag`) re-applies the taxonomy to stored articles. It costs 0 credits.

## Alternatives rejected
- **Dropping filings at ingestion.** Loses data, and the filing count is a weak but real signal.
- **Embedding-based clustering for syndication.** More accurate, but needs a job and thresholds per model. Kept for later (README "with more time").
- **A hand-curated outlet whitelist.** Goes stale; `source_priority` already ships with every article.

## Consequences
The digest talks about company news first. Counts reconcile: `/status` funnel (fetched → unique → linked → news) = board articles = reports. Pattern rules need care when new filing templates appear; tests hold real headlines.
