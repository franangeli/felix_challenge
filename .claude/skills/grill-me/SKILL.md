---
name: grill-me
description: Interrogate the user before any spec or code. Use when starting a feature, when the request is vague, or when the user says "grill me", "definamos", or asks to plan something new. Produces resolved decisions, not code.
---

# grill-me

Goal: reach a definition precise enough to write a spec. A wrong premise costs more than an hour of questions.

## Process
1. Read what exists first: `docs/challenge_mail.txt`, `CONTEXT.md`, `docs/adr/`, `docs/work/*/intent.md` and `docs/work/*/spec.md`. Never ask what the repo already answers.
2. List the design branches (data, ingestion, API, UI, summarization, infra, limits, deliverables).
3. Ask one branch at a time, 1-3 questions, each with your recommended default. Prefer multiple choice. Wait for the answer.
4. Mark each branch **resolved** or **deferred** (with why). Stop when none is open.
5. Write outputs as you go, not at the end:
   - new term -> `CONTEXT.md`
   - settled, hard-to-reverse decision -> `docs/adr/NNNN-slug.md` (copy `0000-template.md`)
   - the whole definition -> `docs/work/NN-<slug>/intent.md`

## Rules
- Do not write code or a plan here. This skill ends at an accepted intent.
- Do not re-interview in later stages. Spec and tickets are written from the answers.
- If you cannot state an acceptance criterion for something, it is still an intent. Keep asking.

## Next
After the user accepts the intent: write `docs/work/NN-<slug>/spec.md` (template in `docs/work/_templates/spec.md`), then split it into vertical tickets (`docs/work/_templates/ticket.md`).
