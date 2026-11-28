# Ticket 23: Runs list and run detail (node graph, waterfall, node inspector)

- Spec: docs/work/04-agent-studio/spec.md (R3.3-4)
- Blocked by: 22
- Status: done

## Slice
In `/studio` the owner filters runs and opens one to see the node graph, the waterfall and each node's input/output, including the exact prompt and the relevance gate.

## Acceptance criterion
```
cd frontend && npx tsc --noEmit && npm run lint && npm run build -> green
Browser: ask "what about me" and "What has the news said about GOOGL?" -> both runs listed; detail shows out_of_scope gate (best similarity vs 0.65) and summarize prompt + tokens
Screenshots 1440 / 390 in the PR
```

## Out of scope
Editing.
