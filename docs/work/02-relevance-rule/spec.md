# Spec: Relevance rule

- Intent: docs/work/02-relevance-rule/intent.md
- ADRs: 0009 (extends 0003, 0004)
- Status: accepted

## Requirements

### R1 Link rule (entity resolution)
1. Each company in `ontology/companies.yaml` has three term lists:
   - `strong`: unambiguous names and all tickers (e.g. alphabet: `Google`, `Alphabet Inc`, `GOOGL`, `GOOG`).
   - `aliases`: products and people (e.g. `YouTube`, `Waymo`, `Sundar Pichai`). Link from the title only.
   - `weak`: ambiguous single words (`Alphabet`, `Amazon`, `Lilly`, `Linde`, `Berkshire`). Count only when a strong or alias term of the same company appears anywhere in the article.
   `exclusions` stay as today (removed before matching).
2. An article links to a company when either:
   - **title**: the title contains a strong or alias term, or a weak term plus another term of that company anywhere in the article -> confidence 1.0;
   - **meta**: title has no term, but the description **lede (first 300 chars)** + keywords contain at least one strong term **and** (2+ non-overlapping mentions, or a ticker) -> confidence 0.7. Only the lede is read because NewsData sometimes puts whole blog bodies in `description` (found in ticket 10 plan).
   Otherwise no link. `MIN_CONFIDENCE` stays 0.5.
3. `resolve_entities` stays a pure function; `matched_terms` records which terms fired.
4. Ontology load fails with a clear error if a term appears in more than one list of the same company, or a ticker is missing from `strong`.

### R2 Re-link existing data
1. CLI `newstracker relink` re-runs entity resolution over every row of `silver.article` with the current ontology, replaces `silver.article_company`, and rebuilds `gold.article_fact` and `gold.article_embedding` for articles whose links changed (deleted when no link remains).
2. 0 API calls, 0 credits. Idempotent: a second run reports `changed=0`.
3. Logs `transform.relink` with `articles`, `linked_before`, `linked_after`, `added`, `removed`.
4. `make relink` wraps it (runs in the `cli` container).

### R3 Search field per query group
1. `query_groups.<slug>.field`: `title` -> param `qInTitle`, `meta` -> param `qInMeta`. Default from `volume`: `high` -> `title`, `low` -> `meta`. `q` is no longer sent.
2. Queries use unambiguous forms (`"Alphabet Inc"` not `Alphabet`; `"Amazon.com"` as today). Max 100 chars still enforced.
3. `bronze.api_response.params` stores the param actually sent.

### R4 Page spread per run
1. Within a run, a group gets page 2+ only after every group in `plan.order` that is due (staleness above zero) has had one request in this run, or has no budget left to take.
2. Pure function in `optimizer.py` decides the next (group, page) given requests made so far; runner only follows it.
3. Caps from ADR 0004 / 0007 unchanged.

### R5 Doctor live through the ledger
1. `newstracker doctor --live` records its NewsData call in `ops.ingest_run` + `ops.credit_ledger` (group `doctor`, message `doctor live check`). Requires a query group-independent ledger row (`query_group` nullable or `doctor` allowed).

### R6 Relevance report
1. CLI `newstracker relevance-report [--hours 24] [--sample 50]` prints: articles fetched in the window, share linked, links per company, and writes a CSV sample of N random linked articles (title, company, matched terms, confidence, link) to `/tmp/relevance_sample.csv` (mounted path printed) for hand labeling.

## Design
- `ontology/model.py`: `Company` gains `strong`, `weak` (default `[]`); validation per R1.4. `QueryGroup` gains `field: Literal["title","meta"] | None`, resolved from `volume`.
- `transform/entities.py`: new rule in `resolve_entities`; counting uses `find_terms` occurrences (needs a `count_terms` helper in `matching.py`).
- `transform/relink.py` (new) + repository functions in `transform/silver.py` style; gold rebuild reuses `enrich/gold.py` per article.
- `ingest/client.py`: `latest(query, field, page)`; param name from field.
- `ingest/optimizer.py`: `next_request(plan, made: dict[group, pages]) -> (group, page) | None`.
- Not chosen: LLM classifier (cost, breaks `LLM_PROVIDER=none`); a score with tunable weights (harder to explain, same result on fixtures).

## Concerns
- Recall drop: news that names the company only in the body is no longer fetched or linked. Accepted in ADR 0009.
- `qInTitle` volume for berkshire / exxon / walmart may be low; switching a group to `meta` is a YAML change.
- Re-link deletes gold rows; the digest for a company can shrink sharply after it. Expected.
- Embeddings for newly linked articles cost CPU time on relink (local model); bounded by silver size (~2.5k).

## Acceptance criteria
1. Fixture tests from real articles: "DNS Zone Configuration…", "Domain Verification…", "How do you save training checkpoints to S3 or GCS safely?" and "…Alphabet Mafia's Displeasure" link to no company; "Los Angeles schools block Google's AI features…" links to alphabet at 1.0.
2. `newstracker relink` on the live DB: second run prints `changed=0`; ledger has no new rows.
3. `newstracker relevance-report --sample 50` -> owner-reviewed labels give precision >= 90%.
4. After 24 h of scheduled runs with R3+R4: share linked >= 70%, no cap exceeded (`ops.credit_ledger` per UTC day <= budget).
5. Optimizer test: 9 due groups, 4 requests -> 4 distinct groups, no page 2.
6. `make test`, `make lint`, CI green.
