"""
tests/test_techniques.py

Unit tests for each attack technique module. The AttackSession is mocked so
these tests run in CI with no network access and no running Juice Shop.

Each test verifies:
  - success path: mock returns the right HTTP response → result.success is True,
    context is populated, payload_summary is set
  - failure path: mock returns a non-200 / empty response → result.success is False,
    context is not polluted
"""

import sys
import os
import pytest
from unittest.mock import MagicMock, patch

# Ensure the engine root is on the path when pytest is run from the repo root
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from techniques.t1110_brute_force import BruteForceLogin
from techniques.t1190_sqli_exploit import SQLiLoginBypass
from techniques.t1213_idor_basket import IDORBasketAccess


# ── Helpers ───────────────────────────────────────────────────────────────────

def mock_session(status: int = 200, body: dict = None):
    """Return a minimal AttackSession mock with controllable responses."""
    session = MagicMock()
    session.timer.return_value = 0.0
    session.elapsed_ms.return_value = 42

    resp = MagicMock()
    resp.status_code = status
    resp.json.return_value = body or {}
    session.post.return_value = resp
    session.get.return_value = resp
    return session


# ── T1110: Brute Force ────────────────────────────────────────────────────────

class TestBruteForce:
    def test_success_on_valid_credential(self):
        session = mock_session(200, {"authentication": {"token": "tok-abc"}})
        ctx = {}
        result = BruteForceLogin().run(session, "http://target", ctx)

        assert result.success is True
        assert result.attempts_count >= 1
        assert result.time_taken_ms == 42
        assert ctx.get("auth_token") == "tok-abc"
        assert result.payload_summary  # non-empty

    def test_failure_when_all_credentials_rejected(self):
        session = mock_session(401, {})
        ctx = {}
        result = BruteForceLogin().run(session, "http://target", ctx)

        assert result.success is False
        assert "auth_token" not in ctx

    def test_failure_when_200_but_no_token(self):
        """Server returns 200 but no auth token in body — should still fail."""
        session = mock_session(200, {"message": "ok"})
        ctx = {}
        result = BruteForceLogin().run(session, "http://target", ctx)

        assert result.success is False

    def test_technique_metadata(self):
        t = BruteForceLogin()
        assert t.technique_id == "T1110"
        assert t.tactic == "Credential Access"


# ── T1190: SQL Injection ──────────────────────────────────────────────────────

class TestSQLiLoginBypass:
    def test_success_on_first_payload(self):
        session = mock_session(200, {"authentication": {"token": "tok-sqli"}})
        ctx = {}
        result = SQLiLoginBypass().run(session, "http://target", ctx)

        assert result.success is True
        assert ctx.get("auth_token") == "tok-sqli"
        assert result.attempts_count == 1

    def test_failure_when_all_payloads_fail(self):
        session = mock_session(401, {})
        ctx = {}
        result = SQLiLoginBypass().run(session, "http://target", ctx)

        assert result.success is False
        assert "auth_token" not in ctx

    def test_technique_metadata(self):
        t = SQLiLoginBypass()
        assert t.technique_id == "T1190"
        assert t.tactic == "Initial Access"

    def test_target_endpoint_recorded(self):
        session = mock_session(200, {"authentication": {"token": "x"}})
        result = SQLiLoginBypass().run(session, "http://target", {})

        assert result.target_endpoint == "/rest/user/login"



