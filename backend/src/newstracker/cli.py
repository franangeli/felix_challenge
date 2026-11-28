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


@app.command("seed")
def seed() -> None:
    """Load the ontology (companies, tickers, aliases, topics) into the database. Idempotent."""
    _bootstrap("cli")
    from newstracker.db import transaction
    from newstracker.ontology import load_ontology
    from newstracker.ontology.seed import seed_ontology

    with transaction() as conn:
        counts = seed_ontology(conn, load_ontology())
    get_logger().info("ontology.seeded", **counts)


@app.command("ingest")
def ingest() -> None:
    """Run one incremental ingestion from NewsData.io within the credit budget."""
    settings = _bootstrap("ingest")
    log = get_logger()
    if settings.newsdata_api_key is None:
        from newstracker.db import transaction
        from newstracker.ingest import repository as repo

        with transaction() as conn:  # visible in /status and Grafana, not silently ignored
            run_id = repo.start_run(conn)
            repo.finish_run(conn, run_id, "skipped", 0, 0, 0, "NEWSDATA_API_KEY not set (demo mode)")
        log.warning("ingest.no_api_key", hint="set NEWSDATA_API_KEY with `make setup`; demo mode only")
        typer.echo("NEWSDATA_API_KEY is not set: ingestion skipped (demo mode). Run `make setup` to add it.")
        return
    from newstracker.db import get_engine
    from newstracker.ingest.client import NewsDataClient
    from newstracker.ingest.runner import run_ingestion

    with NewsDataClient(
        settings.newsdata_api_key.get_secret_value(),
        settings.newsdata_base_url,
        settings.newsdata_timeout_seconds,
    ) as client:
        summary = run_ingestion(get_engine(), settings, client)
    typer.echo(
        f"ingest {summary.status}: {summary.requests} request(s), {summary.credits} credit(s), "
        f"{summary.new_articles} new article(s) {summary.message}".strip()
    )
    if summary.status == "failed":
        raise typer.Exit(code=1)


@app.command("transform")
def transform() -> None:
    """bronze -> silver: normalize, dedup, resolve companies. Processes everything pending."""
    _bootstrap("transform")
    from newstracker.db import get_engine
    from newstracker.transform.silver import run_transform

    total = 0
    while (batch := run_transform(get_engine())).processed:
        total += batch.processed
    typer.echo(f"transform: {total} article(s) processed")


@app.command("enrich")
def enrich() -> None:
    """silver -> gold: tone, topics and embeddings. Processes everything pending."""
    settings = _bootstrap("enrich")
    from newstracker.db import get_engine
    from newstracker.enrich.embeddings import get_embedder
    from newstracker.enrich.gold import run_enrich

    embedder = get_embedder(settings.embedding_model)
    total = 0
    while (batch := run_enrich(get_engine(), embedder)).articles:
        total += batch.articles
    typer.echo(f"enrich: {total} article(s) enriched")


@app.command("demo")
def demo() -> None:
    """Load the SYNTHETIC demo dataset (no API key needed) and run transform + enrich."""
    settings = _bootstrap("demo")
    from newstracker.db import get_engine
    from newstracker.demo.load import load_demo
    from newstracker.enrich.embeddings import get_embedder

    r = load_demo(get_engine(), get_embedder(settings.embedding_model))
    typer.echo(
        f"demo: {r['inserted']} new synthetic article(s) loaded, {r['enriched']} enriched. "
        "They are labelled 'Synthetic Demo Feed'."
    )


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
