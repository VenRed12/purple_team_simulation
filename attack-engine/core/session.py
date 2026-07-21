"""
core/session.py

Thin wrapper around requests.Session so attack modules don't each
reimplement timeout/header handling. Also tracks request count
automatically (used for attempts_count in analytics).
"""

import time
import requests


class AttackSession:
    def __init__(self, base_url: str, timeout: int = 5):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._session = requests.Session()
        self._session.headers.update({"User-Agent": "attack-sim-engine/0.1"})
        self.request_count = 0

    def post(self, path: str, json=None, headers=None):
        self.request_count += 1
        return self._session.post(
            f"{self.base_url}{path}", json=json,
            headers=headers, timeout=self.timeout
        )

    def get(self, path: str, headers=None):
        self.request_count += 1
        return self._session.get(
            f"{self.base_url}{path}", headers=headers, timeout=self.timeout
        )

    def set_auth_token(self, token: str):
        self._session.headers.update({"Authorization": f"Bearer {token}"})

    @staticmethod
    def timer() -> float:
        return time.time()

    @staticmethod
    def elapsed_ms(start: float) -> int:
        return int((time.time() - start) * 1000)
