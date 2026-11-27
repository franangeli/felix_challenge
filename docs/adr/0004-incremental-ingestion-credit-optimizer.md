# 0004. Incremental ingestion with a credit optimizer

- Status: accepted (free-plan details to verify against NewsData docs)
- Date: 2026-11-26

## Context
Free plan: 200 credits/day, 1 credit = 1 request = 10 articles, max 30 credits per 15 min, `/latest` covers 48 h with a 12 h delay, `q` max 100 chars. 96 polls/day at 15 min. Polling every company every cycle would need 1,056 credits/day.

## Decision
**Incremental:** per company keep a watermark (latest `pubDate` seen) and the set of seen `article_id`s. Follow `nextPage` only while a page is entirely new; stop at the first already-seen article. Upsert by `article_id`, so re-reads are harmless.

**Credit optimizer** (runs before every poll, reads `ops.credit_ledger`):
- Hard caps: 200/day minus a reserve (~10%), and 30 per 15 min.
- Allocation by yield: an exponentially weighted average of new articles per credit per company. High-yield companies get polled more often.
- Freshness floor: every company is polled at least every N hours, whatever its yield.
- Grouping: low-yield companies share one request with an OR query (within 100 chars), attributed later by entity resolution (ADR 0003).
- Pagination is allowed only when the last page was all new and budget remains.
- Every call is written to the ledger (credits, new articles, status) before the next decision.

## Alternatives rejected
- Fixed round-robin: wastes credits on quiet companies, misses news on busy ones.
- One OR query for all companies: 10 articles per call is too few for 11 companies, and the query exceeds 100 chars.

## Consequences
More logic to test (pure functions, unit-tested). Deterministic given the ledger state. The daily reset time and `nextPage` behavior must be confirmed.
