"""NewsData.io client: auth by header, typed errors, retries only where they make sense."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from newstracker.logging import get_logger

log = get_logger(__name__)


class NewsDataError(Exception):
    def __init__(self, message: str, status: int | None = None, code: str | None = None):
        super().__init__(message)
        self.status = status
        self.code = code


class AuthError(NewsDataError):
    """401/403: bad key or plan restriction. Never retried."""


class RateLimitedError(NewsDataError):
    def __init__(self, message: str, status: int, code: str | None, retry_after: float | None):
        super().__init__(message, status, code)
        self.retry_after = retry_after


class BadRequestError(NewsDataError):
    """400/422: our request is wrong (e.g. query too long). Skip the group, do not retry."""


class TransientError(NewsDataError):
    """5xx or network problem. Retried with backoff."""


@dataclass
class LatestPage:
    status: int
    body: dict[str, Any]
    results: list[dict[str, Any]]
    next_page: str | None
    api_remaining: int | None
    params: dict[str, Any] = field(default_factory=dict)

    @property
    def credits(self) -> int:
        return 1 if self.status == 200 else 0


def _error_details(resp: httpx.Response) -> tuple[str | None, str]:
    try:
        payload = resp.json()
        results = payload.get("results") or {}
        if isinstance(results, dict):
            return results.get("code"), results.get("message") or resp.text[:200]
    except ValueError:
        pass
    return None, resp.text[:200]


def _int_header(resp: httpx.Response, name: str) -> int | None:
    value = resp.headers.get(name)
    try:
        return int(value) if value is not None else None
    except ValueError:
        return None


SEARCH_PARAMS = {"title": "qInTitle", "meta": "qInMeta"}


class NewsDataClient:
    def __init__(self, api_key: str, base_url: str, timeout: float = 20.0, transport=None):
        self._client = httpx.Client(
            base_url=base_url,
            timeout=timeout,
            headers={"X-ACCESS-KEY": api_key, "User-Agent": "newstracker/0.1"},
            transport=transport,
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> NewsDataClient:
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    @retry(
        retry=retry_if_exception_type(TransientError),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        reraise=True,
    )
    def latest(
        self, query: str, page: str | None = None, language: str = "en", field: str = "meta"
    ) -> LatestPage:
        """Search titles (`field="title"` -> qInTitle) or title + description + keywords (qInMeta).

        Full-text `q` is never sent: it returns articles that mention the company in passing (ADR 0009).
        """
        params: dict[str, Any] = {SEARCH_PARAMS[field]: query, "language": language, "size": 10}
        if page:
            params["page"] = page
        try:
            resp = self._client.get("/latest", params=params)
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            log.warning("newsdata.transport_error", error=type(exc).__name__)
            raise TransientError(f"network error: {type(exc).__name__}") from exc

        status = resp.status_code
        if status == 200:
            body = resp.json()
            return LatestPage(
                status=status,
                body=body,
                results=list(body.get("results") or []),
                next_page=body.get("nextPage"),
                api_remaining=_int_header(resp, "X-API-Limit-Remaining"),
                params=params,
            )

        code, message = _error_details(resp)
        if status in (401, 403):
            raise AuthError(message, status, code)
        if status == 429:
            retry_after = resp.headers.get("Retry-After")
            raise RateLimitedError(message, status, code, float(retry_after) if retry_after else None)
        if status >= 500:
            raise TransientError(message, status, code)
        raise BadRequestError(message, status, code)
