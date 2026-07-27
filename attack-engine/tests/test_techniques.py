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




class TestIDORBasketAccess:
    def test_success_when_foreign_basket_returned(self):
        session = mock_session(200, {"data": {"id": 1, "Products": []}})
        ctx = {}
        result = IDORBasketAccess().run(session, "http://target", ctx)

        assert result.success is True
        assert result.attempts_count >= 1
        assert "ownership check" in result.response_signal.lower()

    def test_failure_when_all_403(self):
        session = mock_session(403, {})
        result = IDORBasketAccess().run(session, "http://target", {})

        assert result.success is False

    def test_skips_own_basket(self):
        """When context has own_basket_id=1, basket 1 should be skipped."""
        calls = []

        session = MagicMock()
        session.timer.return_value = 0.0
        session.elapsed_ms.return_value = 10

        def get_side_effect(path):
            calls.append(path)
            resp = MagicMock()
            # Return 403 for everything to keep test simple
            resp.status_code = 403
            resp.json.return_value = {}
            return resp

        session.get.side_effect = get_side_effect
        IDORBasketAccess().run(session, "http://target", {"own_basket_id": 1})

        probed_ids = [int(c.split("/")[-1]) for c in calls]
        assert 1 not in probed_ids

    def test_technique_metadata(self):
        t = IDORBasketAccess()
        assert t.technique_id == "T1213"
        assert t.tactic == "Collection"

