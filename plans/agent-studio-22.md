# Plan: Ticket 22, Studio admin password

- Spec: specs/agent-studio.md (R2)
- Status: accepted (owner: "hace todo sin preguntarme", 2026-11-28)

## Design
- Settings `ADMIN_PASSWORD`, `STUDIO_SECRET` (SecretStr, empty = unset), `STUDIO_SESSION_HOURS` (12). `env.example` (`__generate__`), `make setup` asks for the password (Enter = keep or generate) and prints where it lives, never the value (ADR 0008).
- `api/studio_auth.py`: stateless token `<exp>.<hmac>`; constant-time compares; 5 failures/min per connection IP -> 429 (not `X-Forwarded-For`, which a client could forge); `require_studio` dependency; Studio disabled (503) without password.
- `api/studio.py`: `public` router (`/status`, `/login`), protected router (`/session`, `/runs`, `/runs/{id}`).
- Next.js: `/studio/login` (server action sets httpOnly SameSite=Lax cookie, expiry = token expiry), `middleware.ts` 307 to login without cookie (a page-level redirect streams 200 because of the root loading skeleton), proxy forwards the cookie as `X-Studio-Token` for `/api/studio/*` only, logout action. Nav item "Agent Studio". Runs list page (filters, search, keyset "older") built here; ticket 23 adds run detail.

## Proof
pytest test_studio_auth (401, login, 429, expiry/tamper, disabled 503) + tracing DB test via token; make test; live: /studio 307 -> login, API 401 without token, 200 with token.
