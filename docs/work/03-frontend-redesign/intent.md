# Intent: Frontend redesign (Felix identity, smooth motion, new views, EN/ES, mobile)

- Author: Francesco (owner), drafted with Claude via /grill-me
- Status: accepted (2026-11-28)
- Date: 2026-11-28

## Problem
The current UI (~750 lines, 4 pages) works but looks generic and changes views without motion. The owner wants the look and feel of a reference screen recording ("Sylva CRM" demo, 15 s, 60 fps) and the visual identity of Felix (https://www.felixpago.com/), the company the take-home is for.

## Reference analysis
**Recording (style, not content):** fixed sidebar with spaces + menu with counters and an active dot, collapsible to icons; top bar with breadcrumb, `⌘K` search, accent "+ New" pill, notifications, avatar; big underlined greeting with a context line; tinted translucent KPI cards (label, big number, thin progress, green delta); 12-month bars with grey track, dashed target line and the current period highlighted; horizontal stage bars; a highlighted "next best move" card with a full-width pill CTA; kanban columns with count + total and avatar cards; reports with metric tabs, totals, animated bars, "The numbers" table and Export CSV.
**Motion (frame by frame):** view change = cross-fade with blur; staggered entry (columns, then cards, ~40-60 ms apart, fade + small rise); bars grow from the baseline and numbers cross-fade on metric change; shape-accurate skeletons before data; sidebar width animates on collapse; subtle hover on items and cards.

**Felix (from its production CSS):**
- Fonts: **Plain** (Extrabold 700 / Black 900, display) and **Saans** (400-600, text). Served by Felix's CDN with `access-control-allow-origin: *` (checked 2026-11-28).
- Tokens: slate `#082422`, brand cyan `#2BF2F1`, lime `#DCFF00`, soft lime `#E3FF32`, linen `#FEFCF9`, stone `#EDEBE9`, concrete `#CFCABF`, sky `#8DFDFA`, light sky `#D4FFFE`, evergreen `#35605F`, papaya `#F26629`, mango `#F19D38`, cactus `#60D06F`, blueberry `#6060BF`, stroke soft `#0824221F`.
- Radii 8 / 16 / 32 px; easing `cubic-bezier(.16,1,.3,1)`; transitions 0.2-0.3 s; shadow `0 20px 40px -12px #0003`.
- Logo: lowercase geometric wordmark "felix", SVG in slate, cyan and white.

## Decisions (resolved in /grill-me)
| # | Branch | Decision |
|---|--------|----------|
| D1 | Fonts | Felix's own Plain + Saans loaded from Felix's CDN (`@font-face` URLs), not copied into the repo. README notes they belong to Felix. Fallback stack: system sans. |
| D2 | Theme | Light: linen background, slate text, white / stone cards, lime and cyan accents. |
| D3 | Scope | Redesign the existing pages **and** add new views: Overview (KPIs, 14-day volume, tone by company, highlighted story, today feed, most covered), News board (kanban by tone or topic, read-only), Reports (metric tabs, grouping, chart, numbers table, CSV export). `⌘K` palette deferred (needs a search endpoint). Default taken from Claude's recommendation; owner did not pick. |
| D4 | Language | English and Spanish, user toggle, remembered per browser. UI strings translated; the AI digest is written in the selected language; article titles stay as published. |
| D5 | Devices | Mobile and desktop. Mobile: bottom navigation + drawer for companies, stacked cards, horizontally scrollable board columns. |
| D6 | Motion | Recording's patterns with Felix's easing: blur cross-fade between routes, staggered entry, growing bars, number cross-fade, shape skeletons, `prefers-reduced-motion` respected. |

## Affected users and systems
- Evaluators at Felix (first impression of the take-home).
- `frontend/` (rewrite of pages and components), API: two read endpoints (articles board, reports) and a `lang` field on `/api/ask`.

## Constraints
- Stack stays Next.js 15 + Tailwind 4; one animation dependency allowed (`motion`).
- Images stay light (ADR 0008 spirit): no new services.
- Data only from what is stored (gold / ops); no new NewsData calls.

## Open questions
- `⌘K` palette: later, with a search endpoint.
- Company logos: tickers / initials badges instead of third-party logos.

## Acceptance (high level, refined in spec)
- Every page uses the Felix tokens and fonts; the Felix wordmark is in the sidebar and as favicon.
- Route change shows the blur cross-fade; board and overview cards enter staggered; bars grow; skeletons show while loading; with reduced motion all of it is instant.
- EN/ES toggle switches every UI string and the next digest language; the choice survives a reload.
- At 390 px wide: no horizontal page scroll, bottom navigation works, board columns scroll sideways.
- Overview, News board and Reports render live data; Reports exports a CSV.
- `npx tsc --noEmit`, `npm run lint`, `npm run build`, `make test`, CI green.
