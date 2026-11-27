import pytest

from newstracker.config import ConfigError, Settings, get_settings
from newstracker.logging import mask_secrets


def test_defaults_are_valid(monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    s = Settings()
    assert s.poll_interval_minutes == 15
    assert s.polls_per_day == 96
    assert s.daily_budget == 180
    assert s.resolved_llm_model == "extractive"


@pytest.mark.parametrize("minutes, polls", [(1, 1440), (15, 96), (60, 24), (1440, 1)])
def test_polls_per_day_follows_interval(monkeypatch, minutes, polls):
    monkeypatch.setenv("POLL_INTERVAL_MINUTES", str(minutes))
    assert Settings().polls_per_day == polls


@pytest.mark.parametrize("bad", ["0", "1441", "abc"])
def test_invalid_interval_fails_with_readable_message(monkeypatch, bad):
    monkeypatch.setenv("POLL_INTERVAL_MINUTES", bad)
    with pytest.raises(ConfigError) as exc:
        get_settings()
    assert "POLL_INTERVAL_MINUTES" in str(exc.value)
    assert "make setup" in str(exc.value)


def test_provider_without_key_explains_fix(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(ConfigError) as exc:
        get_settings()
    assert "ANTHROPIC_API_KEY" in str(exc.value)


def test_provider_with_key(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "google")
    monkeypatch.setenv("GOOGLE_API_KEY", "g-key")
    s = Settings()
    assert s.llm_api_key == "g-key"
    assert s.resolved_llm_model.startswith("gemini")


def test_reserve_must_be_below_budget(monkeypatch):
    monkeypatch.setenv("NEWSDATA_CREDIT_RESERVE", "200")
    with pytest.raises(ConfigError):
        get_settings()


def test_secrets_are_masked():
    assert mask_secrets("https://x/api?apikey=abc123&q=x") == "https://x/api?apikey=***&q=x"
    assert "secretvalue" not in mask_secrets("X-ACCESS-KEY: secretvalue")


def test_empty_keys_count_as_missing(monkeypatch):
    monkeypatch.setenv("NEWSDATA_API_KEY", "")
    monkeypatch.setenv("LLM_MODEL", "  ")
    s = Settings()
    assert s.newsdata_api_key is None
    assert s.resolved_llm_model == "extractive"
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "")
    with pytest.raises(ConfigError):
        get_settings()
