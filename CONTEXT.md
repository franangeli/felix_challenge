# Context: shared vocabulary

One name per idea. Use these terms in code, tickets, commits and reviews. Add a row the first time an idea recurs.

| Term | Meaning |
|------|---------|
| Ticker | Stock symbol we track (NVDA, BRK.B, GOOGL, GOOG, LLY, AMZN, GE, WMT, XOM, NEE, LIN, WELL). |
| Company | Entity behind one or more tickers (GOOGL and GOOG share Alphabet). |
| Poll cycle | One scheduled 15-minute run of the ingestor. |
| Credit | One unit of the NewsData.io daily quota (free plan: 200/day, to be confirmed). |
| Ledger | Table recording every API call and credits spent, used to stay under the daily cap. |
| Article | One news item returned by NewsData.io, stored raw and normalized. |
| Digest | The summary + tone the app returns for a ticker ("what has the news said about X?"). |
| Bronze / Silver / Gold | Postgres schemas: raw responses / clean deduplicated articles / LLM-ready data (ADR 0001). |
| Watermark | Latest `pubDate` seen per company; marks where the next incremental poll starts. |
| Yield | New articles obtained per credit spent, per company; drives the credit optimizer. |
| Credit optimizer | Decides before each poll which company (or group) to query, within the daily and 15-min caps (ADR 0004). |
| Freshness floor | Max time a company can go without being polled, regardless of yield. |
| Ontology | Companies, tickers, aliases, exclusions and topics in the `ontology` schema (ADR 0003). |
| Entity resolution | Deciding whether an article really talks about a company, using aliases and exclusions. |
| Topic | Fixed category assigned per article (earnings, regulation, product, legal, M&A, ...). |
