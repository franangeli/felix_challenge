# 0006. Pluggable LLM provider: OpenAI, Anthropic, Gemini

- Status: accepted
- Date: 2026-11-26

## Context
The evaluator may have a key for only one provider. The owner wants OpenAI, Claude and Gemini as options.

## Decision
- Chat model selected by config: `LLM_PROVIDER` (`openai` | `anthropic` | `google`) and `LLM_MODEL`, built through one factory (LangChain chat model integrations, which LangGraph uses natively). Only the chosen provider's key is required.
- Embeddings are decoupled from the chat provider: a local open-source embedding model by default, so `pgvector` dimension is fixed and switching chat provider never forces re-embedding.
- Structured outputs (router, tone, citations) use the provider's structured-output support, validated with pydantic.
- Per-call log: provider, model, tokens, cost estimate, latency.

## Alternatives rejected
- Single provider: blocks evaluators without that key.
- Provider embeddings: dimension changes per provider, forcing a re-index when switching.

## Consequences
Small abstraction to maintain and test (one smoke test per provider, skipped when its key is absent). Output quality varies by provider; evals report per provider.
