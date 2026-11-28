# Spec: Frontend redesign

- Intent: docs/work/03-frontend-redesign/intent.md
- ADRs: 0010
- Status: accepted

## Requirements

### R1 Design system and shell
1. Tokens (ADR 0010) in `frontend/src/app/globals.css` `@theme`: colors, radii, easing, shadow, font families. No hex values outside the tokens file (lint-style check in CI: `rg '#[0-9a-fA-F]{6}' src --glob '!globals.css'` returns nothing).
2. `@font-face` for Plain 700/900 and Saans 400/500/600 from Felix's CDN, `font-display: swap`.
3. Felix wordmark SVG (slate) in the sidebar; favicon from the wordmark.
4. App shell: desktop sidebar (logo, "Companies" list with ticker badge and article count, menu: Overview, News board, Ask, Reports, Status), collapsible to icons with animated width; top bar with breadcrumb, language toggle, "Ask" accent pill. Mobile (< 768 px): bottom navigation with the 5 menu items, companies in a drawer.
5. Motion primitives in `components/motion.tsx`: `PageTransition` (blur cross-fade, 0.35 s), `Stagger` / `StaggerItem` (fade + 8 px rise, 50 ms step), `GrowBar`, `SwapNumber`, `Skeleton`. All honour `prefers-reduced-motion`.
6. Shared UI: `Card` (tints: lime, cyan, stone, papaya, evergreen), `Kpi`, `Pill`, `Tabs`, `BarChart` (track, target line, highlighted current bar), `StageBars`, `ToneBadge`, `TickerBadge`.

### R2 i18n
1. `src/i18n/en.ts`, `src/i18n/es.ts`; `es` typed as `typeof en` so a missing key fails `tsc`.
2. Locale in cookie `lang` (`en` default, `es`), read by server components; toggle in the top bar sets it and refreshes.
3. Dates and numbers formatted with `Intl` for the locale.

### R3 Overview (`/`)
1. Greeting by time of day + context line (articles today, companies covered, last run).
2. KPI cards: articles today, credits left today, average tone (7 d), companies with news (7 d), each with a delta vs the previous period.
3. 14-day article volume bars, today highlighted, dashed line = daily average.
4. Tone by company (stage-bar style, sorted by volume).
5. Highlighted story: the most covered story of the last 24 h (largest cluster of linked articles by company + topic) with "Ask about it" CTA.
6. "Today" feed (latest 8 linked articles) and "Most covered" leaderboard.
7. Data: new `GET /api/overview`.

### R4 News board (`/board`)
1. Columns by tone (positive / neutral / negative) or by topic (toggle), count per column.
2. Cards: ticker badge, title (link), source, relative date, topics.
3. Filters: company pills ("All" + tickers), period (24 h / 7 d / 30 d).
4. Columns and cards enter staggered; filter change animates layout.
5. Mobile: columns scroll horizontally with snap.
6. Data: new `GET /api/articles?company=&days=&group=tone|topic&limit=`.

### R5 Reports (`/reports`)
1. Metric tabs: articles, average tone, credits spent. Grouping tabs: by day, by company, by topic.
2. Total + highest value, animated bar chart (bars grow, numbers cross-fade on change), "The numbers" table, Export CSV (client-side from the same data).
3. Data: new `GET /api/reports?metric=articles|tone|credits&group=day|company|topic&days=30`.

### R6 Existing pages restyled
1. Company (`/company/[ticker]`): header with ticker badge, KPI row, tone timeline, digest card, article list; staggered.
2. Ask (`/ask`): chat-like panel, streaming answer, citations as cards; suggestion pills.
3. Status (`/status`): credits gauge, recent runs table, layer counts, schedule.
4. `POST /api/ask` and `/api/ask/stream` accept `lang: "en" | "es"` (default `en`); the summarizer writes in that language; the extractive fallback translates its labels.

### R7 Responsive and quality
1. 390 px: no horizontal page scroll, tap targets >= 40 px.
2. Lighthouse-style basics: images sized, fonts swap, no layout shift on skeleton -> data.

## Design
- Server components fetch (as today via `lib/api.ts`), client components animate. Locale read from cookie on the server.
- New backend endpoints are read-only SQL over `gold.article_view`, `gold.company_daily`, `ops.credit_ledger`; logic in a `api/queries.py` module, pure aggregation helpers tested without DB.
- Not chosen: dark theme, route-based locales, ⌘K palette (deferred), drag-and-drop on the board (articles have no editable state).

## Concerns
- Felix CDN fonts: if unreachable, system sans fallback; UI must still be legible.
- Spanish digest quality depends on the LLM provider; with `LLM_PROVIDER=none` only labels change.
- Rewrite size: split into tickets so each PR stays reviewable.

## Acceptance criteria
1. `cd frontend && npx tsc --noEmit && npm run lint && npm run build` green; `make test`, `make lint`, CI green.
2. Token check: no hex colors outside `globals.css`.
3. `/`, `/board`, `/reports`, `/company/GOOGL`, `/ask`, `/status` return 200 and render live data in EN and ES.
4. Screenshots at 1440 px and 390 px of every page attached to the PRs.
5. Reduced motion: no transition durations > 0 (checked with emulation in the browser).
6. `POST /api/ask {"question": "What has the news said about GOOGL?", "lang": "es"}` returns a Spanish summary (with an LLM key).
