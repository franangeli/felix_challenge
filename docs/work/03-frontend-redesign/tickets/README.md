# Tickets: frontend-redesign

Spec: `docs/work/03-frontend-redesign/spec.md`. Each ticket = one branch + one PR. 17-20 only depend on 16.

| # | Ticket | Branch | Blocked by | Acceptance (short) | Status |
|---|--------|--------|------------|--------------------|--------|
| 16 | Felix design system, shell, motion, EN/ES | `feat/16-design-shell` | - | Tokens only in globals.css, Felix fonts, mobile bottom nav, toggle sticks | done |
| 17 | Overview with live KPIs | `feat/17-overview` | 16 | `/api/overview` + animated overview | done |
| 18 | News board (tone / topic kanban) | `feat/18-news-board` | 16 | `/api/articles` + board with filters | done |
| 19 | Reports + CSV export | `feat/19-reports` | 16 | `/api/reports` + tabs, chart, table, CSV | done |
| 20 | Restyle company / ask / status, digest EN/ES | `feat/20-restyle-lang` | 16 | `lang: es` returns Spanish digest | done |
