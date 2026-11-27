# 0005. LangGraph agent with real branches

- Status: accepted
- Date: 2026-11-26

## Context
The app must answer "what has the news said about X?". Users may also ask free-form questions ("what was said about Nvidia's chips?"). A linear prompt is enough for the first, not for the second.

## Decision
A LangGraph graph inside the FastAPI service:
1. **router**: extracts ticker(s), period and topic using the ontology (ADR 0003); picks the path.
2. **retrieve**: company digest path = SQL over `gold` filtered by ticker/date/topic; free question path = hybrid search (pgvector + ontology filters).
3. **summarize**: groups by topic, uses tone precomputed at enrichment, every claim cites article ids.
4. **verify_citations**: checks each claim against retrieved articles; on failure loops back to summarize (max 1 retry), then answers with what is supported.
Guardrails: answer only from retrieved articles; say so when data is missing or stale (12 h API delay). Prompts versioned in the repo. Tokens, cost and latency logged per node.

## Alternatives rejected
- Single prompt: no path for free-form questions, no citation check.
- Plain RAG chain: no routing or verification step.

## Consequences
Graph branches are explainable and testable node by node. More code than a single call; justified by the two question types and the citation loop.
