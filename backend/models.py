import uuid
from sqlalchemy import Column, String, Boolean, Integer, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from database import Base


class CampaignRun(Base):
    __tablename__ = "campaign_runs"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    started_at = Column(DateTime)
    finished_at = Column(DateTime, nullable=True)
    target_url = Column(Text)
    status = Column(String(32), default="running")


class AttackAttempt(Base):
    __tablename__ = "attack_attempts"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(UUID(as_uuid=True), ForeignKey("campaign_runs.id"))
    technique_id = Column(Text)
    technique_name = Column(Text)
    tactic = Column(Text)
    target_endpoint = Column(Text, nullable=True)
    payload_summary = Column(Text, nullable=True)
    attempts_count = Column(Integer, nullable=True)
    success = Column(Boolean, nullable=True)
    time_taken_ms = Column(Integer, nullable=True)
    response_signal = Column(Text, nullable=True)
    started_at = Column(DateTime, nullable=True)
    ended_at = Column(DateTime, nullable=True)


class AttckMitigation(Base):
    __tablename__ = "attck_mitigations"
    mitigation_id = Column(Text, primary_key=True)
    name = Column(Text)
    description = Column(Text)


class TechniqueMitigationMap(Base):
    __tablename__ = "technique_mitigation_map"
    technique_id = Column(Text, ForeignKey("attck_techniques.technique_id"), primary_key=True)
    mitigation_id = Column(Text, ForeignKey("attck_mitigations.mitigation_id"), primary_key=True)
