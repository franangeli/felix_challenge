# Ticket 22: Studio admin password

- Spec: docs/work/04-agent-studio/spec.md (R2)
- Blocked by: 21
- Status: done

## Slice
`/studio` asks for the admin password; with it the owner sees a placeholder runs page; `/api/studio/*` rejects requests without a valid token.

## Acceptance criterion
```
cd backend && uv run pytest tests/test_studio_auth.py -q   -> 401 without token, 429 after 5 bad logins, expired token rejected
make setup (non-interactive) writes ADMIN_PASSWORD prompt + STUDIO_SECRET; env.example documents both
Browser: /studio -> /studio/login; wrong password -> error; right -> /studio
```

## Out of scope
Runs UI details.
