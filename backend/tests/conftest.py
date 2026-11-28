import os

import pytest

from newstracker.config import get_settings


@pytest.fixture(autouse=True)
def _clean_settings_cache(monkeypatch):
    """Each test sees settings built from its own environment, never the developer's .env."""
    monkeypatch.chdir(os.path.dirname(__file__))
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def db_available() -> bool:
    return bool(os.environ.get("DATABASE_URL"))


requires_db = pytest.mark.skipif(not db_available(), reason="DATABASE_URL not set")
