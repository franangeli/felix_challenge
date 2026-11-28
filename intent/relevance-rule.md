# Intent: Relevance rule (queries and links that do not pollute the data)

- Author: Francesco (owner), drafted with Claude via /grill-me
- Status: accepted (2026-11-28)
- Date: 2026-11-28

## Problem
Live data after one day of scheduled ingestion (2,464 articles):
- **Noisy queries.** `q` searches the full article body, so 70% of fetched articles never mention the company in title, description or keywords (alphabet: 607 of 777 unlinked). Those credits are wasted.
- **False links.** One alias anywhere in the description links at confidence 0.7 (threshold 0.5). Tutorials such as "DNS Zone Configuration: How to Assert Node.js Environment Ownership..." get linked to Alphabet and Amazon because they mention Google and AWS in passing. These links reach gold, so they reach the digest.
- **Ambiguous aliases.** "Alphabet" alone matches "the Alphabet Mafia"; same risk for Amazon, Lilly, Linde, Berkshire.
- **Credit starvation.** One run spent all 4 requests paging alphabet; the other 8 groups got nothing that run.

Probe on 2026-11-28 (1 credit, ledgered): the free plan accepts `qInMeta`, but it barely filters: 10/10 results matched the terms in metadata, only 1 was really about Google.

## Decisions (resolved in /grill-me)
| # | Branch | Decision |
|---|--------|----------|
| P1 | Where to search | Per query group, set in the ontology YAML: `volume: high` groups use `qInTitle`; `volume: low` groups use `qInMeta`. `q` (full text) is no longer used. |
| P2 | What counts as "about the company" | Link when the article title contains a company alias. Description or keywords alone link only with a strong alias **and** either 2+ alias mentions or a ticker. A single passing mention does not link. |
| P4 | Ambiguous terms | Queries use the unambiguous form (`"Alphabet Inc"`, not `Alphabet`). Ambiguous single words are **weak aliases**: they count only when another alias of the same company appears in the article. |
| P3 | Existing data | Re-run entity resolution over all of silver and rebuild gold. Bronze is untouched (no credits). Unlinked articles stay in silver; they never reach gold. |
| P5 | Credit spread | At most 1 page per group per run while any due group has not been polled in that run. Extra pages only with budget left after every due group had its turn. |

## Proposed outcome
Fewer, better articles per credit, and gold contains only articles that are actually about the company. Same budget, same caps (ADR 0004 and 0007 unchanged in their limits).

## Affected users and systems
- Ontology YAML (`query_groups`: search field; `companies`: strong / weak aliases).
- Ingest client and credit optimizer (search param, page cap per run).
- Silver entity resolution; a re-link command over existing silver.
- Digest quality in the agent and UI.

## Constraints
- Free plan: 200 credits/day, 30 per 15 min, `qInTitle` / `qInMeta` max 100 chars, 10 articles/credit.
- No LLM required (P2 is a deterministic rule; works with `LLM_PROVIDER=none`).
- All calls keep going through the credit ledger.

## Open questions
- `qInTitle` volume for groups like berkshire or exxon: if a high group returns too little, it may move to `qInMeta` (YAML change, no code change).
- Gap found on the way: `newstracker doctor --live` calls NewsData without writing the ledger. Fix as a separate ticket.

## Acceptance (high level, refined in spec)
- Regression fixtures from real articles: the three tutorials (DNS Zone, Domain Verification, training checkpoints) and "Alphabet Mafia" are not linked to any company; "Los Angeles schools block Google's AI features" is linked to Alphabet.
- Hand-labeled sample of 50 linked articles after re-link: precision >= 90% (owner reviews the labels).
- After 24 h of scheduled runs: share of fetched articles that end up linked goes from ~30% to >= 70%, with no run exceeding the credit caps.
- Every group with `due` status gets at least 1 request per run before any group gets page 2 (optimizer test).
- Re-link command is idempotent and spends 0 credits; `make test`, lint and CI green.
