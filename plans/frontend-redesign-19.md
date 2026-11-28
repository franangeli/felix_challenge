# Plan: Ticket 19, reports

- Spec: specs/frontend-redesign.md (R5)
- Status: accepted (owner: "hace todo sin preguntarme", 2026-11-28)

## Design
- `GET /api/reports?metric=articles|tone|credits&group=day|company|topic&days=30`: articles = distinct linked articles; tone = average tone score; credits = `ops.credit_ledger` (per day or per query group, labelled with its companies; credits per topic -> 422 because credits are spent per query group). Pure `report_summary()` gives total (sum; article-weighted mean for tone) and highest row.
- `/reports`: metric and grouping tabs (sliding pill), total and highest with `SwapNumber`, bars that regrow on every change (lime = highest, tone bars green/orange by sign), "The numbers" table with share, client-side CSV export; selection kept in the URL. Nav item "Reports"; the mobile bottom bar keeps five items and the Agent Studio moves to the drawer.

## Proof
`test_report_summary_sum_and_weighted_tone`, `test_reports` (DB); tsc, eslint, build; screenshots.
