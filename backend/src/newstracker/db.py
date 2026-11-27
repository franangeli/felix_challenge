"""Database engine and migrations."""

from __future__ import annotations

from contextlib import contextmanager
from functools import lru_cache
from importlib import resources

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import Connection

from newstracker.config import get_settings


@lru_cache
def get_engine() -> Engine:
    return create_engine(get_settings().database_url, pool_pre_ping=True, future=True)


@contextmanager
def transaction() -> Connection:
    with get_engine().begin() as conn:
        yield conn


def alembic_config() -> Config:
    script_location = str(resources.files("newstracker") / "migrations")
    cfg = Config()
    cfg.set_main_option("script_location", script_location)
    cfg.set_main_option("sqlalchemy.url", get_settings().database_url.replace("%", "%%"))
    return cfg


def upgrade() -> None:
    command.upgrade(alembic_config(), "head")


def ping() -> bool:
    with get_engine().connect() as conn:
        return conn.execute(text("select 1")).scalar() == 1
