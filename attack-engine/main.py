"""
main.py

Orchestrator. Reads a campaign YAML, dynamically loads each technique
module in order, executes it, and passes a shared context dict forward
so later steps can use state captured by earlier ones (e.g. auth token
from SQLi step → IDOR step).
"""

import os
import sys
import importlib
import yaml

from core.session import AttackSession
from core.logger import RunLogger

TARGET_URL = os.environ.get("TARGET_URL", "http://localhost:3000")
CAMPAIGN_PATH = os.environ.get("CAMPAIGN_PATH", "campaigns/juiceshop_full_chain.yaml")


def load_campaign(path: str) -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def run_campaign(campaign: dict):
    session = AttackSession(TARGET_URL)
    logger = RunLogger(TARGET_URL)
    run_id = logger.start_run()
    print(f"[+] Started run {run_id} → {TARGET_URL}")

    context = {}
    overall_status = "completed"

    for step in campaign["techniques"]:
        module = importlib.import_module(step["module"])
        technique = getattr(module, step["class"])()

        print(f"[>] {technique.technique_id} — {technique.technique_name}")
        result = technique.run(session, TARGET_URL, context)
        logger.log_attempt(technique, result)

        status = "SUCCESS ✓" if result.success else "FAILED  ✗"
        print(f"    {status}  {result.response_signal}")

        if not result.success and not step.get("continue_on_failure", True):
            print(f"[!] Halting: {technique.technique_id} failed and is non-continuable")
            overall_status = "aborted"
            break

    logger.finish_run(status=overall_status)
    print(f"[+] Run {run_id} → {overall_status}")


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(__file__))
    campaign = load_campaign(CAMPAIGN_PATH)
    run_campaign(campaign)
