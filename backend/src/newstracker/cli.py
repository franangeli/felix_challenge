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
            repo.finish_run(conn, run_id, "skipped", 0, 0, 0, "NEWSDATA_API_KEY not set")
        log.warning("ingest.no_api_key", hint="set NEWSDATA_API_KEY with `make setup`")
        typer.echo(
            "NEWSDATA_API_KEY is not set: ingestion skipped. Run `make setup` to add it (or `make demo` for synthetic data)."
        )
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


@app.command("relink")
def relink() -> None:
    """Re-apply the relevance rule to stored articles and rebuild gold. No API calls, 0 credits."""
    settings = _bootstrap("relink")
    from newstracker.db import get_engine
    from newstracker.enrich.embeddings import get_embedder
    from newstracker.transform.relink import run_relink

    s = run_relink(get_engine(), get_embedder(settings.embedding_model))
    typer.echo(
        f"relink: {s.articles} article(s) checked, linked {s.linked_before} -> {s.linked_after}, "
        f"links +{s.added} -{s.removed}, changed={s.changed_articles}, re-enriched {s.reenriched}"
    )


@app.command("retag")
def retag() -> None:
    """Re-apply topic tagging (incl. institutional filings) to every stored fact. No API calls, 0 credits."""
    _bootstrap("retag")
    from newstracker.db import get_engine
    from newstracker.enrich.gold import run_retag

    changed, total = run_retag(get_engine())
    typer.echo(f"retag: {changed} of {total} article(s) changed topics")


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


@app.command("doctor")
def doctor(
    live: bool = typer.Option(False, help="Also call NewsData (1 credit) and the LLM (paid call)"),
) -> None:
    """Check configuration, database, migrations, ontology, data layers and (optionally) API keys."""
    settings = _bootstrap("doctor")
    from sqlalchemy import text

    from newstracker.db import get_engine

    ok = True

    def check(name: str, passed: bool, detail: str = "") -> None:
        nonlocal ok
        ok &= passed
        typer.echo(f"  [{'ok' if passed else 'FAIL'}] {name}{': ' + detail if detail else ''}")

    typer.echo("Configuration")
    check(
        ".env valid",
        True,
        f"interval {settings.poll_interval_minutes} min, budget {settings.daily_budget}/day",
    )
    check(
        "NewsData key",
        True,
        "configured"
        if settings.newsdata_api_key
        else "not set -> no live news (make demo loads synthetic data)",
    )
    check("LLM", True, f"{settings.llm_provider} / {settings.resolved_llm_model}")

    typer.echo("Database")
    try:
        with get_engine().connect() as conn:
            version = conn.execute(text("SELECT version_num FROM public.alembic_version")).scalar()
            companies = conn.execute(text("SELECT count(*) FROM ontology.company")).scalar()
            counts = conn.execute(
                text(
                    "SELECT (SELECT count(*) FROM bronze.article_raw), (SELECT count(*) FROM silver.article), "
                    "(SELECT count(*) FROM gold.article_fact)"
                )
            ).one()
        check("connection", True)
        check("migrations", version is not None, f"revision {version}")
        check("ontology seeded", companies == 11, f"{companies} companies")
        check(
            "data",
            True,
            f"bronze {counts[0]}, silver {counts[1]}, gold {counts[2]}"
            + ("" if counts[2] else " -> `make ingest` (or `make demo` without a key)"),
        )
    except Exception as exc:
        check("connection", False, f"{type(exc).__name__}: {str(exc)[:120]}")

    if live:
        typer.echo("Live checks")
        if settings.newsdata_api_key:
            from newstracker.ingest.client import NewsDataClient
            from newstracker.ingest.runner import probe_newsdata

            with NewsDataClient(
                settings.newsdata_api_key.get_secret_value(), settings.newsdata_base_url
            ) as c:
                probe = probe_newsdata(get_engine(), settings, c)
            check("NewsData key", probe.ok, probe.detail)
        if settings.llm_provider != "none":
            from newstracker.agent.providers import build_chat_model

            try:
                build_chat_model(settings).invoke("Reply with OK.")
                check("LLM key", True)
            except Exception as exc:
                check("LLM key", False, f"{type(exc).__name__}: {str(exc)[:120]}")
    typer.echo("All good." if ok else "Some checks failed: see above.")
    if not ok:
        raise typer.Exit(code=1)


@app.command("probe")
def probe() -> None:
    """Check the NewsData key with one call through the credit ledger (1 credit). Used by `make install`.

    Prints `ok|fail|skipped <detail>` (or `nokey`). Exit 0 = key works or check skipped by the caps,
    1 = key rejected or API error, 2 = no key configured.
    """
    settings = _bootstrap("probe")
    if settings.newsdata_api_key is None:
        typer.echo("nokey NEWSDATA_API_KEY is not set")
        raise typer.Exit(code=2)
    from newstracker.db import get_engine
    from newstracker.ingest.client import NewsDataClient
    from newstracker.ingest.runner import probe_newsdata
    from newstracker.install_info import credits_today

    with NewsDataClient(
        settings.newsdata_api_key.get_secret_value(),
        settings.newsdata_base_url,
        settings.newsdata_timeout_seconds,
    ) as client:
        result = probe_newsdata(get_engine(), settings, client)
    word = "ok" if result.ok and result.called else ("skipped" if result.ok else "fail")
    used = credits_today(get_engine())
    typer.echo(f"{word} {result.detail}; {used}/{settings.daily_budget} credits used today")
    if not result.ok:
        raise typer.Exit(code=1)


@app.command("plan")
def plan() -> None:
    """Credits the next ingest run may spend (upper bound from the planner). No API call, 0 credits."""
    settings = _bootstrap("plan")
    from newstracker.db import get_engine
    from newstracker.install_info import planned_credits

    n, reason = planned_credits(get_engine(), settings)
    typer.echo(f"credits {n} {reason}")


@app.command("stats")
def stats() -> None:
    """Funnel, credits and per-company counts as plain lines (`funnel`, `credits`, `company`). 0 credits."""
    settings = _bootstrap("stats")
    from newstracker.db import get_engine
    from newstracker.install_info import credits_today, install_stats, stats_lines

    engine = get_engine()
    funnel, companies = install_stats(engine)
    for line in stats_lines(funnel, companies, credits_today(engine), settings.daily_budget):
        typer.echo(line)


@app.command("config")
def show_config() -> None:
    """Validate .env and print the effective (non-secret) configuration."""
    s = _bootstrap("cli")
    typer.echo(f"poll interval: {s.poll_interval_minutes} min ({s.polls_per_day} polls/day)")
    typer.echo(f"credit budget: {s.daily_budget}/day (reserve {s.newsdata_credit_reserve})")
    typer.echo(f"newsdata key: {'set' if s.newsdata_api_key else 'not set (no live news)'}")
    typer.echo(f"llm: {s.llm_provider} / {s.resolved_llm_model}")


def main() -> None:  # pragma: no cover
    sys.exit(app())
