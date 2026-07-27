"""
tests/test_api.py

FastAPI TestClient tests using dependency_overrides to inject a mock DB
session. No live Postgres or attack-engine container required — safe to
run in any CI environment without services.

Coverage:
  - /api/health
  - GET /api/runs            (empty, populated)
  - GET /api/runs/{id}       (found, not found)
  - GET /api/analytics/heatmap
  - GET /api/mitigations/{tid}
  - POST /api/runs/trigger   (engine reachable, engine unreachable)
"""

import sys
import os
import uuid
import datetime
from unittest.mock import MagicMock, AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

# Put backend/ on path so `from main import app` works when pytest is run
# from the repo root (which CI does via `pytest backend/tests/`).
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from main import app
from database import get_db


# ── DB mock factory ───────────────────────────────────────────────────────────

def make_db_mock():
    return MagicMock()


def override_db(db_mock):
    app.dependency_overrides[get_db] = lambda: db_mock
    yield
    app.dependency_overrides.pop(get_db, None)


client = TestClient(app, raise_server_exceptions=False)


# ── /api/health ───────────────────────────────────────────────────────────────

def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


# ── GET /api/runs ─────────────────────────────────────────────────────────────

def test_list_runs_empty():
    db = make_db_mock()
    db.query.return_value.order_by.return_value.all.return_value = []
    app.dependency_overrides[get_db] = lambda: db

    r = client.get("/api/runs")
    assert r.status_code == 200
    assert r.json() == []


def test_list_runs_returns_summary():
    run_id = uuid.uuid4()
    run = MagicMock()
    run.id = run_id
    run.started_at = datetime.datetime(2024, 1, 1, 12, 0, 0)
    run.finished_at = datetime.datetime(2024, 1, 1, 12, 0, 5)
    run.target_url = "http://juice-shop:3000"
    run.status = "completed"

    db = make_db_mock()
    # First call: query CampaignRun → returns [run]
    # Second call: query AttackAttempt → returns []
    db.query.return_value.order_by.return_value.all.return_value = [run]
    db.query.return_value.filter.return_value.all.return_value = []
    app.dependency_overrides[get_db] = lambda: db

    r = client.get("/api/runs")
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 1
    assert data[0]["id"] == str(run_id)
    assert data[0]["status"] == "completed"
    assert data[0]["technique_count"] == 0


# ── GET /api/runs/{id} ────────────────────────────────────────────────────────

def test_get_run_not_found():
    db = make_db_mock()
    db.query.return_value.filter.return_value.first.return_value = None
    app.dependency_overrides[get_db] = lambda: db

    r = client.get(f"/api/runs/{uuid.uuid4()}")
    assert r.status_code == 404


def test_get_run_found_with_attempts():
    run_id = uuid.uuid4()
    run = MagicMock()
    run.id = run_id
    run.started_at = datetime.datetime(2024, 1, 1, 12, 0, 0)
    run.finished_at = datetime.datetime(2024, 1, 1, 12, 0, 5)
    run.target_url = "http://juice-shop:3000"
    run.status = "completed"

    attempt = MagicMock()
    attempt.id = uuid.uuid4()
    attempt.technique_id = "T1190"
    attempt.technique_name = "Exploit Public-Facing Application (SQL Injection)"
    attempt.tactic = "Initial Access"
    attempt.target_endpoint = "/rest/user/login"
    attempt.payload_summary = "Boolean SQL injection"
    attempt.attempts_count = 1
    attempt.success = True
    attempt.time_taken_ms = 42
    attempt.response_signal = "HTTP 200 + token"

    db = make_db_mock()
    db.query.return_value.filter.return_value.first.return_value = run
    db.query.return_value.filter.return_value.all.return_value = [attempt]
    app.dependency_overrides[get_db] = lambda: db

    r = client.get(f"/api/runs/{run_id}")
    assert r.status_code == 200
    data = r.json()
    assert data["id"] == str(run_id)
    assert len(data["attempts"]) == 1
    a = data["attempts"][0]
    assert a["technique_id"] == "T1190"
    assert a["success"] is True
    assert a["severity_label"] == "Critical"   # 1 attempt, 42ms → Critical
    assert a["severity_score"] == 95


# ── GET /api/analytics/heatmap ────────────────────────────────────────────────

def test_heatmap_empty():
    db = make_db_mock()
    db.query.return_value.all.return_value = []
    app.dependency_overrides[get_db] = lambda: db

    r = client.get("/api/analytics/heatmap")
    assert r.status_code == 200
    assert r.json() == []


def test_heatmap_aggregates_correctly():
    def make_attempt(tid, tname, tactic, success):
        a = MagicMock()
        a.technique_id, a.technique_name, a.tactic, a.success = tid, tname, tactic, success
        return a

    attempts = [
        make_attempt("T1190", "SQLi", "Initial Access", True),
        make_attempt("T1190", "SQLi", "Initial Access", True),
        make_attempt("T1190", "SQLi", "Initial Access", False),
        make_attempt("T1110", "Brute Force", "Credential Access", False),
    ]

    db = make_db_mock()
    db.query.return_value.all.return_value = attempts
    app.dependency_overrides[get_db] = lambda: db

    r = client.get("/api/analytics/heatmap")
    assert r.status_code == 200
    data = {row["technique_id"]: row for row in r.json()}

    assert data["T1190"]["success_count"] == 2
    assert data["T1190"]["fail_count"] == 1
    assert data["T1110"]["success_count"] == 0
    assert data["T1110"]["fail_count"] == 1


# ── GET /api/mitigations/{tid} ────────────────────────────────────────────────

def test_mitigations_no_mappings():
    db = make_db_mock()
    db.query.return_value.filter.return_value.all.return_value = []
    app.dependency_overrides[get_db] = lambda: db

    r = client.get("/api/mitigations/T1190")
    assert r.status_code == 200
    assert r.json() == []


def test_mitigations_returns_list():
    mapping = MagicMock()
    mapping.mitigation_id = "M1036"

    mit = MagicMock()
    mit.mitigation_id = "M1036"
    mit.name = "Accounts Partitioning"
    mit.description = "Limit privileges by creating separate accounts."

    db = make_db_mock()
    # First filter call (TechniqueMitigationMap): returns [mapping]
    # Second filter call (AttckMitigation.in_): returns [mit]
    db.query.return_value.filter.return_value.all.side_effect = [[mapping], [mit]]
    app.dependency_overrides[get_db] = lambda: db

    r = client.get("/api/mitigations/T1190")
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 1
    assert data[0]["mitigation_id"] == "M1036"


# ── POST /api/runs/trigger ────────────────────────────────────────────────────

def test_trigger_engine_unreachable():
    """When the attack engine is not up, trigger should return 502."""
    import httpx
    with patch("routers.runs.httpx.AsyncClient") as MockClient:
        mock_instance = AsyncMock()
        mock_instance.__aenter__.return_value = mock_instance
        mock_instance.__aexit__.return_value = None
        mock_instance.post.side_effect = httpx.ConnectError("refused")
        MockClient.return_value = mock_instance

        r = client.post("/api/runs/trigger")
        assert r.status_code == 502
