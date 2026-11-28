# Plan: Ticket 18, news board

- Spec: specs/frontend-redesign.md (R4)
- Status: accepted (owner: "hace todo sin preguntarme", 2026-11-28)

## Design
- `GET /api/articles?company=&days=&group=tone|topic`: reads `gold.article_view` (last N days, optional company by ticker or slug), pure `board_columns()` buckets rows by tone (3 fixed columns) or by topic (ontology order + other; an article can sit in several topics), collapses syndicated copies per column (`dedupe_feed`) and keeps 30 cards per column with the full count.
- `/board`: server renders the first state from the URL; the client refetches on filter change (period pills, company pills, tone/topic toggle) and updates the URL with `replaceState`. Columns enter staggered, cards use layout animations so filter changes reflow smoothly; old cards fade while loading. Mobile: columns 85vw with horizontal snap. Nav item "News board".

## Proof
`test_board_columns_by_tone_and_topic`, `test_articles_board` (DB); tsc, eslint, build; screenshots tone (EN desktop) and topic + NVDA (ES mobile).
