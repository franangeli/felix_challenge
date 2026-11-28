import httpx
import pytest
import respx

from newstracker.ingest.client import (
    AuthError,
    BadRequestError,
    NewsDataClient,
    RateLimitedError,
    TransientError,
)

BASE = "https://newsdata.test/api/1"


def client():
    return NewsDataClient("secret-key", BASE, timeout=2)


@respx.mock
def test_success_uses_header_auth_and_parses():
    route = respx.get(f"{BASE}/latest").mock(
        return_value=httpx.Response(
            200,
            json={"status": "success", "results": [{"article_id": "x"}], "nextPage": "123"},
            headers={"X-API-Limit-Remaining": "150"},
        )
    )
    page = client().latest("Nvidia")
    req = route.calls.last.request
    assert req.headers["X-ACCESS-KEY"] == "secret-key"
    assert "apikey" not in str(req.url)
    assert req.url.params["size"] == "10" and req.url.params["language"] == "en"
    assert req.url.params["qInMeta"] == "Nvidia" and "q" not in req.url.params
    assert page.results[0]["article_id"] == "x" and page.next_page == "123"
    assert page.api_remaining == 150 and page.credits == 1


@respx.mock
def test_auth_error_not_retried():
    route = respx.get(f"{BASE}/latest").mock(
        return_value=httpx.Response(
            401, json={"status": "error", "results": {"code": "Unauthorized", "message": "bad key"}}
        )
    )
    with pytest.raises(AuthError) as exc:
        client().latest("x")
    assert exc.value.code == "Unauthorized" and route.call_count == 1


@respx.mock
def test_rate_limit_carries_retry_after():
    respx.get(f"{BASE}/latest").mock(
        return_value=httpx.Response(
            429,
            json={"status": "error", "results": {"code": "RateLimitExceeded"}},
            headers={"Retry-After": "12"},
        )
    )
    with pytest.raises(RateLimitedError) as exc:
        client().latest("x")
    assert exc.value.retry_after == 12


@respx.mock
def test_server_error_retried_then_succeeds(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda *_: None)
    route = respx.get(f"{BASE}/latest").mock(
        side_effect=[httpx.Response(500), httpx.Response(200, json={"results": [], "nextPage": None})]
    )
    page = client().latest("x")
    assert route.call_count == 2 and page.results == []


@respx.mock
def test_server_error_gives_up_after_three(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda *_: None)
    route = respx.get(f"{BASE}/latest").mock(return_value=httpx.Response(503))
    with pytest.raises(TransientError):
        client().latest("x")
    assert route.call_count == 3


@respx.mock
def test_unprocessable_is_bad_request():
    respx.get(f"{BASE}/latest").mock(
        return_value=httpx.Response(
            422, json={"status": "error", "results": {"code": "UnsupportedQueryLength"}}
        )
    )
    with pytest.raises(BadRequestError) as exc:
        client().latest("x" * 200)
    assert exc.value.code == "UnsupportedQueryLength"


@pytest.mark.parametrize("field, param", [("title", "qInTitle"), ("meta", "qInMeta")])
@respx.mock
def test_search_field_selects_param(field, param):
    """ADR 0009: never the full-text `q`, which returns articles that only mention the company in passing."""
    route = respx.get(f"{BASE}/latest").mock(
        return_value=httpx.Response(200, json={"status": "success", "results": []})
    )
    page = client().latest('"Alphabet Inc" OR Google', field=field)
    params = route.calls.last.request.url.params
    assert params[param] == '"Alphabet Inc" OR Google' and "q" not in params
    assert page.params[param] == '"Alphabet Inc" OR Google'
