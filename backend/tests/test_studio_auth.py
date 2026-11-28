import pytest
from fastapi.testclient import TestClient

from newstracker.api import studio_auth
from newstracker.config import Settings


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD", "s3cret-pass")
    monkeypatch.setenv("STUDIO_SECRET", "x" * 32)
    studio_auth._failures.clear()
    from newstracker.config import get_settings

    get_settings.cache_clear()
    import newstracker.api.main as api

    return TestClient(api.app)


def test_protected_routes_need_token(client):
    assert client.get("/api/studio/runs").status_code == 401
    assert client.get("/api/studio/session", headers={"X-Studio-Token": "123.bad"}).status_code == 401
    assert client.get("/api/studio/status").json() == {"enabled": True}


def test_login_then_access(client):
    assert client.post("/api/studio/login", json={"password": "nope"}).status_code == 401
    r = client.post("/api/studio/login", json={"password": "s3cret-pass"})
    assert r.status_code == 200
    token = r.json()["token"]
    assert client.get("/api/studio/session", headers={"X-Studio-Token": token}).json() == {"ok": True}


def test_rate_limit_after_five_failures(client):
    for _ in range(5):
        assert client.post("/api/studio/login", json={"password": "bad"}).status_code == 401
    assert client.post("/api/studio/login", json={"password": "s3cret-pass"}).status_code == 429


def test_expired_and_tampered_tokens_rejected(monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD", "pw")
    monkeypatch.setenv("STUDIO_SECRET", "y" * 32)
    s = Settings()
    token, exp = studio_auth.issue_token(s, now=1_000_000)
    assert studio_auth.token_valid(token, s, now=1_000_000)
    assert not studio_auth.token_valid(token, s, now=exp + 1)
    assert not studio_auth.token_valid(f"{exp + 999}.{token.split('.')[1]}", s, now=1_000_000)


def test_disabled_without_password(monkeypatch):
    monkeypatch.delenv("ADMIN_PASSWORD", raising=False)
    monkeypatch.setenv("ADMIN_PASSWORD", "")
    from newstracker.config import get_settings

    get_settings.cache_clear()
    import newstracker.api.main as api

    c = TestClient(api.app)
    assert c.get("/api/studio/status").json() == {"enabled": False}
    assert c.get("/api/studio/runs").status_code == 503
    assert c.post("/api/studio/login", json={"password": "x"}).status_code == 503
