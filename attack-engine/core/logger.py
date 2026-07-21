"""
core/logger.py

Writes each campaign run and its per-technique attempt results to Postgres.
The backend API reads these tables to power the dashboard.
"""

import os
import uuid
import datetime
import psycopg2

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://attacksim:attacksim_dev_only@localhost:5432/attacksim"
)


class RunLogger:
    def __init__(self, target_url: str):
        self.conn = psycopg2.connect(DATABASE_URL)
        self.run_id = str(uuid.uuid4())
        self.target_url = target_url

    def start_run(self) -> str:
        with self.conn.cursor() as cur:
            cur.execute(
                """INSERT INTO campaign_runs (id, started_at, target_url, status)
                   VALUES (%s, %s, %s, 'running')""",
                (self.run_id, datetime.datetime.utcnow(), self.target_url),
            )
        self.conn.commit()
        return self.run_id

    def log_attempt(self, technique, result):
        with self.conn.cursor() as cur:
            cur.execute(
                """INSERT INTO attack_attempts
                   (id, run_id, technique_id, technique_name, tactic,
                    target_endpoint, payload_summary, attempts_count, success,
                    time_taken_ms, response_signal, started_at, ended_at)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (
                    str(uuid.uuid4()), self.run_id,
                    technique.technique_id, technique.technique_name, technique.tactic,
                    result.target_endpoint, result.payload_summary,
                    result.attempts_count, result.success,
                    result.time_taken_ms, result.response_signal,
                    datetime.datetime.utcnow(), datetime.datetime.utcnow(),
                ),
            )
        self.conn.commit()

    def finish_run(self, status: str = "completed"):
        with self.conn.cursor() as cur:
            cur.execute(
                "UPDATE campaign_runs SET finished_at=%s, status=%s WHERE id=%s",
                (datetime.datetime.utcnow(), status, self.run_id),
            )
        self.conn.commit()
