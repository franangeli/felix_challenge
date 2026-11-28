"""`doctor --live` spends its NewsData credit through the ledger like every other call (ticket 14)."""

import httpx
import respx
from sqlalchemy import text

from newstracker.config import Settings
from tests.conftest import requires_db
from tests.test_ingest_runner import BASE, page, setup_db


def _ledger(engine):
    with engine.connect() as conn:
        return conn.execute(
            text("SELECT query_group, credits, http_status, error_code FROM ops.credit_ledger")
        ).all()


@requires_db
@respx.mock
def test_probe_records_one_ledger_row(monkeypatch):
    monkeypatch.setenv("NEWSDATA_API_KEY", "k")
    monkeypatch.setenv("NEWSDATA_BASE_URL", BASE)
    from newstracker.ingest.client import NewsDataClient
    from newstracker.ingest.runner import probe_newsdata

    engine = setup_db()
    respx.get(f"{BASE}/latest").mock(
        return_value=httpx.Response(200, json=page("d", 3), headers={"X-API-Limit-Remaining": "150"})
    )
    s = Settings()
    with NewsDataClient("k", BASE) as client:
        result = probe_newsdata(engine, s, client)

    assert result.ok and result.called
    assert "3 results" in result.detail
    assert _ledger(engine) == [("doctor", 1, 200, None)]
    with engine.connect() as conn:
        run = conn.execute(text("SELECT status, requests, credits, message FROM ops.ingest_run")).one()
    assert tuple(run) == ("success", 1, 1, "doctor")


@requires_db
@respx.mock
def test_probe_error_costs_zero_and_is_recorded(monkeypatch):
    monkeypatch.setenv("NEWSDATA_API_KEY", "k")
    from newstracker.ingest.client import NewsDataClient
    from newstracker.ingest.runner import probe_newsdata

    engine = setup_db()
    respx.get(f"{BASE}/latest").mock(
        return_value=httpx.Response(401, json={"status": "error", "results": {"code": "Unauthorized"}})
    )
    with NewsDataClient("k", BASE) as client:
        result = probe_newsdata(engine, Settings(), client)

    assert not result.ok and result.called
    rows = _ledger(engine)
    assert len(rows) == 1 and rows[0][0] == "doctor" and rows[0][1] == 0 and rows[0][2] == 401


@requires_db
@respx.mock
def test_probe_skipped_when_budget_spent(monkeypatch):
    monkeypatch.setenv("NEWSDATA_API_KEY", "k")
    from newstracker.ingest import repository as repo
    from newstracker.ingest.client import NewsDataClient
    from newstracker.ingest.runner import probe_newsdata

    engine = setup_db()
    s = Settings()
    with engine.begin() as conn:
        run_id = repo.start_run(conn)
        conn.execute(
            text(
                "INSERT INTO ops.credit_ledger (run_id, query_group, page, credits) VALUES (:r, 'g', 1, :c)"
            ),
            {"r": run_id, "c": s.daily_budget},
        )
    route = respx.get(f"{BASE}/latest").mock(return_value=httpx.Response(200, json=page("x", 1)))
    with NewsDataClient("k", BASE) as client:
        result = probe_newsdata(engine, s, client)

    assert result.ok and not result.called
    assert not route.called
    assert len(_ledger(engine)) == 1
