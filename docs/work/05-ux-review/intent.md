# Intent: UX review fixes (round 05)

The whole app was reviewed as the challenge reviewer would use it (role: ML/LLM data engineer, company: Felix, task: answer "What has the news said about AMZN?"). The review produced 18 findings. This round fixes all of them. Decisions: ADR 0013.

| # | Finding | Fix |
|---|---|---|
| 1 | 13F filings dominate the AMZN digest, tagged as earnings | `holdings` topic by pattern; one deterministic digest point; hidden from lists by default |
| 2 | Syndicated copies repeat in lists and in two tone columns | Story collapsing (exact + near-identical, same company, 48 h) before bucketing |
| 3 | Tone pill says positive, rationale says mixed | Computed tone passed to the prompt; tone excludes filings |
| 4 | Totals differ across pages | `/status` funnel with reasons; board shows stories and articles |
| 5 | Volume average counts days before collection | Average over days with data; label shows the real range |
| 6 | Deltas against an uncollected period | Delta hidden until the previous period is covered |
| 7 | "178 of 180" unexplained | Hint names plan, reserve and reset |
| 8 | Story of the moment inflated, off-topic | Counted in distinct stories, filings and "other" excluded |
| 9 | "Most covered" repeats "Tone by company" | Replaced by "What the news is about" (topic mix with tone) |
| 10 | Citations numbered 1, 2, 12, 30 | Renumbered 1..n in the UI; the trace keeps the original refs |
| 11 | "Other" is the 2nd topic | Label "Unclassified", more keywords, new `consumer` topic, `make retag` |
| 12 | Source quality invisible | Source tier (major / small site / company source), long tail ranked last, confidence line |
| 13 | 30-day chart with dual axis over 3 days | Single-axis stacked bars, note while history is young |
| 14 | Reports chart with 4 giant bars | Table plus a note until 7 days of history |
| 15 | Company article list long, repeats sources | Topic chips, filings chip, collapsed to 8, deduplicated |
| 16 | Board columns endless, filings flood "Negative" | Filings hidden with a toggle, "show more" per column |
| 17 | Studio: citations as floats, two prompt label formats, 1-bar daily chart | JSON re-indented, migration to `summarize@v1`, chart from 2 days |
| 18 | Greeting, "day(s)", example chip repeating the placeholder | Title "Overview", real plurals, new placeholder |

Acceptance: `make test`, frontend type check, lint and build, `make verify` PASS, and screenshots of every page in EN/ES at desktop and mobile width.
