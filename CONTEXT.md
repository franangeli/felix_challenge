# Context: shared vocabulary

One name per idea. Use these terms in code, tickets, commits and reviews. Add a row the first time an idea recurs.

| Term | Meaning |
|------|---------|
| Ticker | Stock symbol we track (NVDA, BRK.B, GOOGL, GOOG, LLY, AMZN, GE, WMT, XOM, NEE, LIN, WELL). |
| Company | Entity behind one or more tickers (GOOGL and GOOG share Alphabet). |
| Poll cycle | One scheduled run of the ingestor, every `POLL_INTERVAL_MINUTES` (default 15, ADR 0007). |
| Credit | One unit of the NewsData.io daily quota (free plan: 200/day, 1 request = 1 credit = up to 10 articles). |
| Ledger | Table recording every API call and credits spent, used to stay under the daily cap. |
| Article | One news item returned by NewsData.io, stored raw and normalized. |
| Digest | The summary + tone the app returns for a ticker ("what has the news said about X?"). |
| Bronze / Silver / Gold | Postgres schemas: raw responses / clean deduplicated articles / one row per article and company with tone, topics and embedding (ADR 0001). |
| Watermark | Latest `pubDate` seen per query group; marks where the next incremental poll starts. |
| Yield | New articles obtained per credit spent, per company; drives the credit optimizer. |
| Credit optimizer | Decides before each poll which company (or group) to query, within the daily and 15-min caps (ADR 0004). |
| Freshness floor | Max time a company can go without being polled, regardless of yield. |
| Ontology | Companies, tickers, aliases, exclusions and topics in the `ontology` schema (ADR 0003). |
| Entity resolution | Deciding whether an article really talks about a company, using aliases and exclusions. |
| Relevance rule | When an article counts as about a company: a strong term or alias in the title, or a strong term plus a second mention or a ticker in the first 300 characters of the description + keywords. Articles from excluded sources never count (ADR 0009). |
| Strong term | Unambiguous company name or ticker (Google, GOOGL, ExxonMobil). Can link from the description lede. (`strong` in `companies.yaml`.) |
| Alias | Product or person (AWS, YouTube, Jensen Huang). Links from the title only. (`aliases`.) |
| Weak term | Ambiguous single word (Alphabet, Lilly, Linde). Counts only next to another term of the same company. (`weak`.) |
| Excluded source | NewsData `source_id` of a developer how-to platform (dev.to, DZone…); its articles never link to a company. |
| Verify | `make verify`: end-to-end smoke check of a running stack, exit 0 = working. |
| Search field | NewsData parameter a query group searches: `qInTitle` (high volume) or `qInMeta` (low volume). |
| Re-link | Re-running entity resolution over existing silver and rebuilding gold, without new API calls. |
| Topic | Fixed category assigned per article (earnings, regulation, product, legal, M&A, ...). |
| Design tokens | Felix colors, radii, easing and fonts as CSS variables in `frontend/src/app/globals.css`; the only place hex values live (ADR 0010). |
| App shell | Sidebar + top bar on desktop, bottom navigation + companies drawer on mobile, wrapping every page. |
| News board | Read-only kanban of stored articles, columns by tone or topic (`/board`). |
| Highlighted story | Most covered company + topic cluster of the last 24 h, shown on the Overview. |
| Locale | UI language, `en` or `es`, stored in the `lang` cookie; also sets the digest language. |
| Run | One question answered by the agent, stored in `agent.run` with its route, timings, tokens and config versions (ADR 0011). |
| Span | One execution of one agent node inside a run (`agent.span`): input, output, prompt, raw response, timing. |
| Agent Studio | Password-protected `/studio` pages: runs, run detail, prompt/parameter editor, metrics. |
| Config version | Immutable version of a prompt or of the agent parameters; one is active per name; publish and rollback switch it. |
| Draft run | A run made by "Try it" with an unpublished config version; flagged `is_draft`. |
| Relevance gate | Check in `retrieve`: a free question with no company and no topic needs an article with similarity >= `relevance_min`, else the route is `out_of_scope`. |
