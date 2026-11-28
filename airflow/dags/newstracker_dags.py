"""News pipeline DAGs (ADR 0002, 0007).

ingest_newsdata  runs every POLL_INTERVAL_MINUTES (from .env, validated, default 15).
transform_silver runs when ingest publishes the bronze asset (data-aware scheduling).
enrich_gold      runs when transform publishes the silver asset.

Business logic lives in the `newstracker` package; tasks only call its CLI, so everything is
testable without Airflow and the credit optimizer, not the schedule, protects the API budget.
"""

from __future__ import annotations

import logging
import os
from datetime import UTC, datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG, Asset

log = logging.getLogger(__name__)

BRONZE = Asset("postgres://postgres/newstracker/bronze/article_raw")
SILVER = Asset("postgres://postgres/newstracker/silver/article")

DEFAULT_INTERVAL = 15


def poll_interval_minutes() -> int:
    raw = os.environ.get("POLL_INTERVAL_MINUTES", str(DEFAULT_INTERVAL))
    try:
        value = int(raw)
    except ValueError:
        value = -1
    if not 1 <= value <= 1440:
        log.error("POLL_INTERVAL_MINUTES=%r is invalid (1..1440); using %s", raw, DEFAULT_INTERVAL)
        return DEFAULT_INTERVAL
    return value


DEFAULT_ARGS = {"retries": 1, "retry_delay": timedelta(minutes=1), "owner": "newstracker"}
START = datetime(2026, 1, 1, tzinfo=UTC)

with DAG(
    dag_id="ingest_newsdata",
    description="Incremental NewsData.io ingestion within the credit budget",
    schedule=timedelta(minutes=poll_interval_minutes()),
    start_date=START,
    catchup=False,
    max_active_runs=1,
    default_args=DEFAULT_ARGS,
    tags=["newstracker", "bronze"],
    doc_md=__doc__,
):
    BashOperator(task_id="ingest", bash_command="newstracker ingest", outlets=[BRONZE])

with DAG(
    dag_id="transform_silver",
    description="bronze -> silver: normalize, dedup, entity resolution",
    schedule=[BRONZE],
    start_date=START,
    catchup=False,
    max_active_runs=1,
    default_args=DEFAULT_ARGS,
    tags=["newstracker", "silver"],
):
    BashOperator(task_id="transform", bash_command="newstracker transform", outlets=[SILVER])

with DAG(
    dag_id="enrich_gold",
    description="silver -> gold: tone, topics, embeddings",
    schedule=[SILVER],
    start_date=START,
    catchup=False,
    max_active_runs=1,
    default_args=DEFAULT_ARGS,
    tags=["newstracker", "gold"],
):
    BashOperator(task_id="enrich", bash_command="newstracker enrich")
