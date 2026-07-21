CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE campaign_runs (
    id UUID PRIMARY KEY,
    started_at TIMESTAMP NOT NULL,
    finished_at TIMESTAMP,
    target_url TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'running'
);

CREATE TABLE attack_attempts (
    id UUID PRIMARY KEY,
    run_id UUID REFERENCES campaign_runs(id),
    technique_id TEXT NOT NULL,
    technique_name TEXT NOT NULL,
    tactic TEXT NOT NULL,
    target_endpoint TEXT,
    payload_summary TEXT,
    attempts_count INT,
    success BOOLEAN,
    time_taken_ms INT,
    response_signal TEXT,
    started_at TIMESTAMP,
    ended_at TIMESTAMP
);

CREATE TABLE attck_techniques (
    technique_id TEXT PRIMARY KEY,
    name TEXT,
    tactic TEXT,
    description TEXT
);

CREATE TABLE attck_mitigations (
    mitigation_id TEXT PRIMARY KEY,
    name TEXT,
    description TEXT
);

CREATE TABLE technique_mitigation_map (
    technique_id TEXT REFERENCES attck_techniques(technique_id),
    mitigation_id TEXT REFERENCES attck_mitigations(mitigation_id),
    PRIMARY KEY (technique_id, mitigation_id)
);

CREATE INDEX idx_attempts_run_id ON attack_attempts(run_id);
CREATE INDEX idx_attempts_technique ON attack_attempts(technique_id);
