"""Database access for ingestion: ledger, group state, bronze writes."""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import bindparam, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.engine import Connection

from newstracker.ingest.optimizer import GroupState, LedgerStats


def ledger_stats(conn: Connection, now: datetime) -> LedgerStats:
    row = conn.execute(
        text(
            """
            SELECT
              coalesce(sum(credits) FILTER (WHERE called_at >= date_trunc('day', :now AT TIME ZONE 'UTC')
                                                             AT TIME ZONE 'UTC'), 0) AS credits_today,
              count(*) FILTER (WHERE called_at > :now - interval '15 minutes') AS requests_15m,
              max(called_at) AS last_request_at
            FROM ops.credit_ledger
            WHERE called_at >= :now - interval '1 day'
            """
        ),
        {"now": now},
    ).one()
    remaining = conn.execute(
        text(
            """SELECT api_remaining FROM ops.credit_ledger
               WHERE api_remaining IS NOT NULL
                 AND called_at >= date_trunc('day', :now AT TIME ZONE 'UTC') AT TIME ZONE 'UTC'
               ORDER BY called_at DESC LIMIT 1"""
        ),
        {"now": now},
    ).scalar()
    return LedgerStats(
        credits_today=int(row.credits_today),
        requests_last_15m=int(row.requests_15m),
        api_remaining=remaining,
        last_request_at=row.last_request_at,
    )


def group_states(conn: Connection) -> list[GroupState]:
    rows = conn.execute(
        text("SELECT query_group, yield_ewma, last_polled_at FROM ops.query_group_state ORDER BY query_group")
    ).all()
    return [GroupState(r.query_group, float(r.yield_ewma), r.last_polled_at) for r in rows]


def group_watermark(conn: Connection, group: str) -> datetime | None:
    return conn.execute(
        text("SELECT watermark FROM ops.query_group_state WHERE query_group = :g"), {"g": group}
    ).scalar()


def start_run(conn: Connection) -> uuid.UUID:
    run_id = uuid.uuid4()
    conn.execute(text("INSERT INTO ops.ingest_run (run_id) VALUES (:id)"), {"id": run_id})
    return run_id


def finish_run(
    conn: Connection,
    run_id: uuid.UUID,
    status: str,
    requests: int,
    credits: int,
    new_articles: int,
    message: str | None,
) -> None:
    conn.execute(
        text(
            """UPDATE ops.ingest_run SET finished_at = now(), status = :status, requests = :requests,
                   credits = :credits, new_articles = :new_articles, message = :message
               WHERE run_id = :id"""
        ),
        {
            "id": run_id,
            "status": status,
            "requests": requests,
            "credits": credits,
            "new_articles": new_articles,
            "message": message,
        },
    )


def record_ledger(
    conn: Connection,
    *,
    run_id: uuid.UUID,
    group: str,
    page: int,
    http_status: int | None,
    error_code: str | None,
    credits: int,
    results: int,
    new_articles: int,
    api_remaining: int | None,
) -> None:
    conn.execute(
        text(
            """INSERT INTO ops.credit_ledger (run_id, query_group, page, http_status, error_code, credits,
                   results, new_articles, api_remaining)
               VALUES (:run_id, :group, :page, :http_status, :error_code, :credits, :results,
                   :new_articles, :api_remaining)"""
        ),
        {
            "run_id": run_id,
            "group": group,
            "page": page,
            "http_status": http_status,
            "error_code": error_code,
            "credits": credits,
            "results": results,
            "new_articles": new_articles,
            "api_remaining": api_remaining,
        },
    )


def store_response(
    conn: Connection,
    *,
    run_id: uuid.UUID,
    group: str,
    params: dict[str, Any],
    http_status: int,
    credits: int,
    body: dict[str, Any] | None,
) -> int:
    stmt = text(
        """INSERT INTO bronze.api_response (run_id, query_group, params, http_status, credits, body)
           VALUES (:run_id, :group, :params, :http_status, :credits, :body) RETURNING id"""
    ).bindparams(bindparam("params", type_=JSONB), bindparam("body", type_=JSONB))
    return conn.execute(
        stmt,
        {
            "run_id": run_id,
            "group": group,
            "params": params,
            "http_status": http_status,
            "credits": credits,
            "body": body,
        },
    ).scalar_one()


def seen_ids(conn: Connection, ids: list[str]) -> set[str]:
    if not ids:
        return set()
    rows = conn.execute(
        text("SELECT article_id FROM bronze.article_raw WHERE article_id = ANY(:ids)"), {"ids": ids}
    ).scalars()
    return set(rows)


def upsert_articles(conn: Connection, *, response_id: int, group: str, results: list[dict[str, Any]]) -> int:
    """Insert new articles, refresh last_seen_at of known ones. Returns number of new rows."""
    new = 0
    for item in results:
        article_id = item.get("article_id")
        if not article_id:
            conn.execute(
                text(
                    """INSERT INTO ops.rejected_record (stage, ref, reason, payload)
                       VALUES ('ingest', :ref, 'missing article_id', CAST(:payload AS jsonb))"""
                ),
                {"ref": group, "payload": json.dumps(item)},
            )
            continue
        inserted = conn.execute(
            text(
                """INSERT INTO bronze.article_raw (article_id, first_response_id, query_group, payload)
                   VALUES (:id, :resp, :group, CAST(:payload AS jsonb))
                   ON CONFLICT (article_id) DO UPDATE SET last_seen_at = now()
                   RETURNING (xmax = 0) AS inserted"""
            ),
            {"id": article_id, "resp": response_id, "group": group, "payload": json.dumps(item)},
        ).scalar_one()
        new += int(bool(inserted))
    return new


def update_group_state(
    conn: Connection, *, group: str, polled_at: datetime, yield_ewma: float, watermark: datetime | None
) -> None:
    conn.execute(
        text(
            """UPDATE ops.query_group_state SET last_polled_at = :polled_at, yield_ewma = :yield_ewma,
                   watermark = coalesce(:watermark, watermark), polls = polls + 1
               WHERE query_group = :group"""
        ),
        {"group": group, "polled_at": polled_at, "yield_ewma": yield_ewma, "watermark": watermark},
    )
