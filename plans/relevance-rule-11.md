# Plan: Ticket 11, re-link existing silver and rebuild gold

- Spec: specs/relevance-rule.md (R2)
- Ticket: tickets/relevance-rule/11-relink.md
- Status: accepted

## Dry run on the live DB (2026-11-28, read-only)
2,088 non-duplicate silver articles: linked 766 -> 504; 315 links removed, 1 added (ge_aerospace).
Removed by company: alphabet 108, amazon 84, nvidia 48, walmart 45, exxon 12, eli_lilly 9, berkshire 4, linde 4, welltower 1.
Random sample of removed links is noise ("Arsenal given asking price..." -> alphabet, "Washoe County deputies..." -> alphabet).

## Design
- `transform/relink.py`
  - pure `diff_links(old: dict[company_id, (confidence, terms)], new: dict[company_id, (confidence, terms)]) -> LinkDiff(added, removed, changed)`.
  - `run_relink(engine, embedder) -> RelinkSummary(articles, linked_before, linked_after, added, removed, changed_articles)`:
    1. One transaction: for each non-duplicate silver article, resolve with the current ontology, diff against `silver.article_company`.
    2. Changed article: replace its `silver.article_company` rows, delete its `gold.article_fact` rows, set `silver.article.enriched_at = NULL`. If it has no link left, delete its `gold.article_embedding`.
    3. Commit, then `run_enrich` in a loop until nothing pending (rebuilds facts and embeddings only for changed articles; same code path as the DAG).
  - Logs `transform.relink` with the summary.
- `cli.py`: `newstracker relink`. `Makefile`: `make relink` (cli container, seeds first so the ontology in DB matches the YAML).
- Bronze untouched, no NewsData client imported: 0 credits by construction.

## Files that change
- `backend/src/newstracker/transform/relink.py` (new)
- `backend/src/newstracker/cli.py`, `Makefile`
- `backend/tests/test_relink.py` (new): pure diff tests + DB test (requires_db)
- `README.md`: `make relink` in the commands table

## Order of work
1. Failing tests: `diff_links` cases; DB test that seeds a noisy link (DNS tutorial linked to alphabet + amazon) and a real one, runs relink, asserts noisy link + its gold fact + embedding gone, real one kept, second run `changed_articles == 0`, ledger row count unchanged.
2. Implement `relink.py`, CLI, make target.
3. `make test`, `make lint`.
4. Live: ledger count before, `make relink` twice, ledger count after, `/api/ask` GOOGL citations.

## Risks
- Running while the Airflow transform runs: both touch `silver.article_company`. Relink locks rows in one transaction; worst case a newly transformed article is resolved twice with the same rule (same result). Recommend running with the DAG paused; documented in README.
- Re-embedding CPU: only changed articles that still have links (~1 here).
- Not chosen: recompute gold for every article (slower, re-embeds all ~800); migration-based relink (business logic must live in `newstracker`, not migrations).

## Proof
```
cd backend && uv run pytest tests/test_relink.py -q              -> pass
make test / make lint                                             -> green
psql: select count(*) from ops.credit_ledger                      -> N
make relink   -> transform.relink linked_before=766 linked_after~504 removed~315
make relink   -> changed_articles=0
psql: select count(*) from ops.credit_ledger                      -> N
curl POST /api/ask GOOGL -> no "DNS Zone" / "Domain Verification" citation
```
