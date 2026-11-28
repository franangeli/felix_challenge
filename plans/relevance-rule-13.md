# Plan: Ticket 13, one page per group before any group pages

- Spec: specs/relevance-rule.md (R4)
- Ticket: tickets/relevance-rule/13-page-spread.md
- Status: accepted (owner: "termina el 12 y el 13", 2026-11-28)

## Design
- `optimizer.py`: pure `next_group(order, progress) -> str | None`. `GroupProgress(pages, can_page, done)`.
  Pass 1: first group in priority order with `pages == 0` and not done. Pass 2: first group with `can_page`.
  Else None. All groups in `plan.order` count as due (the optimizer already ranks them).
- `runner.py`: the per-group nested loop becomes one loop over `next_group`, keeping per-group page token,
  watermark, new and credits; group state is updated at the end for every group that spent credits.
  Error handling unchanged (auth / rate limit stop the run; bad request / transient end that group).

## Files that change
- `backend/src/newstracker/ingest/optimizer.py`, `backend/src/newstracker/ingest/runner.py`
- `backend/tests/test_optimizer.py` (spread cases), `backend/tests/test_ingest_runner.py` (DB: 4 requests -> 4 distinct groups, page 1 each)

## Risks
- Runner refactor touches the error paths: covered by existing runner tests (auth failure, incremental, rate limit).
- Fewer deep pages for a busy group in one run: by design; it catches up in later runs (watermark).

## Proof
```
cd backend && uv run pytest tests/test_optimizer.py -k spread -q -> pass
make test / make lint -> green
make ingest -> first ingest.page events are distinct groups, all page 1
```
