"""Agent Studio access (ADR 0011): admin password -> signed, expiring session token.

Token = "<expires_unix>.<hex hmac_sha256(STUDIO_SECRET, expires_unix)>". Stateless, so a restart keeps
sessions; rotating STUDIO_SECRET logs everyone out. Failed logins are rate limited per client IP.
"""

from __future__ import annotations

import hashlib
import hmac
import time
from collections import defaultdict, deque

from fastapi import Header, HTTPException, Request

from newstracker.config import Settings, get_settings
from newstracker.logging import get_logger

log = get_logger(__name__)

MAX_FAILURES = 5
WINDOW_SECONDS = 60
_failures: dict[str, deque[float]] = defaultdict(deque)


def _secret(settings: Settings) -> bytes:
    if settings.studio_secret is not None:
        return settings.studio_secret.get_secret_value().encode()
    # No dedicated secret: derive one from the password (still unguessable without it).
    return hashlib.sha256(b"studio:" + settings.admin_password.get_secret_value().encode()).digest()


def _sign(expires: int, settings: Settings) -> str:
    return hmac.new(_secret(settings), str(expires).encode(), hashlib.sha256).hexdigest()


def enabled(settings: Settings) -> bool:
    return settings.admin_password is not None


def issue_token(settings: Settings, now: float | None = None) -> tuple[str, int]:
    expires = int((now or time.time()) + settings.studio_session_hours * 3600)
    return f"{expires}.{_sign(expires, settings)}", expires


def token_valid(token: str | None, settings: Settings, now: float | None = None) -> bool:
    if not token or "." not in token or not enabled(settings):
        return False
    exp_s, sig = token.split(".", 1)
    if not exp_s.isdigit() or int(exp_s) < (now or time.time()):
        return False
    return hmac.compare_digest(sig, _sign(int(exp_s), settings))


def check_rate(client: str, now: float | None = None) -> None:
    now = now or time.time()
    q = _failures[client]
    while q and q[0] < now - WINDOW_SECONDS:
        q.popleft()
    if len(q) >= MAX_FAILURES:
        raise HTTPException(429, "Too many failed logins. Try again in a minute.")


def record_failure(client: str, now: float | None = None) -> None:
    _failures[client].append(now or time.time())


def password_ok(candidate: str, settings: Settings) -> bool:
    return enabled(settings) and hmac.compare_digest(
        candidate.encode(), settings.admin_password.get_secret_value().encode()
    )


def require_studio(request: Request, x_studio_token: str | None = Header(default=None)) -> None:
    """FastAPI dependency for every /api/studio route except login and status."""
    settings = get_settings()
    if not enabled(settings):
        raise HTTPException(503, "Agent Studio is disabled: set ADMIN_PASSWORD with `make setup`.")
    if not token_valid(x_studio_token, settings):
        raise HTTPException(401, "Studio login required.")
