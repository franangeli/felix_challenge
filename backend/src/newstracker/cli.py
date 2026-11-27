"""`newstracker` command line: used by Airflow tasks, `make` targets and humans."""

from __future__ import annotations

import sys

import typer

from newstracker.config import ConfigError, get_settings
from newstracker.logging import configure_logging, get_logger

app = typer.Typer(no_args_is_help=True, add_completion=False, help="Company News Tracker CLI")
db_app = typer.Typer(no_args_is_help=True, help="Database commands")
app.add_typer(db_app, name="db")


def _bootstrap(service: str):
    try:
        settings = get_settings()
    except ConfigError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=2) from None
    configure_logging(service, settings.log_level, settings.log_format)
    return settings


@db_app.command("upgrade")
def db_upgrade() -> None:
    """Apply all migrations (idempotent)."""
    _bootstrap("migrate")
    from newstracker import db

    db.upgrade()
    get_logger().info("db.upgraded")


@app.command("config")
def show_config() -> None:
    """Validate .env and print the effective (non-secret) configuration."""
    s = _bootstrap("cli")
    typer.echo(f"poll interval: {s.poll_interval_minutes} min ({s.polls_per_day} polls/day)")
    typer.echo(f"credit budget: {s.daily_budget}/day (reserve {s.newsdata_credit_reserve})")
    typer.echo(f"newsdata key: {'set' if s.newsdata_api_key else 'MISSING (demo mode only)'}")
    typer.echo(f"llm: {s.llm_provider} / {s.resolved_llm_model}")


def main() -> None:  # pragma: no cover
    sys.exit(app())
