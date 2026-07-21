"""
core/attack_base.py

Every attack module subclasses AttackTechnique. Keeping techniques as
self-contained classes means adding a new ATT&CK technique to a campaign
is just: write a new file in techniques/, register it in the campaign YAML.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class AttemptResult:
    success: bool
    attempts_count: int
    time_taken_ms: int
    response_signal: str      # human-readable evidence of success/failure
    payload_summary: str      # sanitized description — never raw exploit strings
    target_endpoint: str = ""
    extra: dict = field(default_factory=dict)  # optional bag for captured state


class AttackTechnique(ABC):
    technique_id: str = ""
    technique_name: str = ""
    tactic: str = ""

    @abstractmethod
    def run(self, session, target_url: str, context: dict) -> AttemptResult:
        """
        Execute this technique against target_url.
        `context` carries state forward through the chain
        (e.g. an auth token from a prior SQLi step feeds the IDOR step).
        Must return AttemptResult — never raise on expected failure paths.
        """
        raise NotImplementedError
