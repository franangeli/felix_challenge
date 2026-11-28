# Plan: Ticket 17, Overview with live KPIs

- Spec: specs/frontend-redesign.md (R3)
- Ticket: tickets/frontend-redesign/17-overview.md
- Status: accepted (owner: "si y comenza ya", 2026-11-28)

## Backend: `GET /api/overview`
- `api/overview.py`: pure helpers `delta(cur, prev)`, `fill_days(rows, days, today)`, `pick_highlight(clusters)`; `build_overview(conn, settings)` runs the SQL.
- KPIs: new articles (24 h, by ingest time `bronze.article_raw.first_seen_at`, linked only) vs previous 24 h; credits left today (budget - used); average tone 7 d vs previous 7 d; companies with news 7 d vs previous 7 d.
- `volume`: distinct linked articles per day by `pub_date`, last 14 days, zero-filled, plus the average.
- `tone_by_company`: 7 d, sorted by volume.
- `highlight`: largest company + topic cluster (topic != other) of the last **48 h** (spec said 24 h; NewsData free plan delays articles ~12 h, so 24 h by `pub_date` is often nearly empty). Latest 3 articles of the cluster.
- `today`: latest 8 linked articles. `leaderboard`: top 5 companies by 7 d articles with share.

## Frontend: `/`
- Greeting by local hour (good morning / afternoon / evening) + context line.
- Tinted KPI cards (lime, light sky, stone, lychee) with `SwapNumber` and delta chip.
- `VolumeChart`: 14 bars with stone track, dashed average line, today in lime, bars grow staggered.
- Tone by company: horizontal `GrowBar` rows coloured by tone.
- Highlight card (evergreen/slate with lime CTA "Ask about it" -> `/ask?q=...`).
- Today feed + Most covered leaderboard.
- All strings in `en` / `es`. The old home (big ask box + company grid) is replaced; Ask lives in `/ask`.

## Changes found while verifying
- Feed and highlight collapse syndicated copies whose titles differ only by a " - Source" suffix (`dedupe_feed`, tested).
- Volume chart drops leading empty days (young dataset), keeping at least 7.
- Ticker badge colour is stable per ticker, not per list position.

## Files
- `backend/src/newstracker/api/overview.py` (new), `api/main.py`, `backend/tests/test_overview.py` (new), `backend/tests/test_api.py`.
- `frontend/src/lib/api.ts` (types), `frontend/src/app/page.tsx`, `frontend/src/components/overview/*`, `frontend/src/i18n/{en,es}.ts`, `frontend/src/app/ask/page.tsx` (read `?q=`).

## Proof
```
cd backend && uv run pytest tests/test_overview.py -q; make test; make lint
cd frontend && npx tsc --noEmit && npm run lint && npm run build
curl -s localhost:8000/api/overview | jq 'keys'
screenshots 1440 / 390, EN / ES
```
