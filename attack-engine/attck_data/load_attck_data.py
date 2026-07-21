"""
attck_data/load_attck_data.py

One-time setup: downloads MITRE's published enterprise-attack.json
STIX bundle and populates the reference tables in Postgres.

Run after `docker compose up -d`:
    DATABASE_URL=postgresql://attacksim:attacksim_dev_only@localhost:5432/attacksim \
      python attck_data/load_attck_data.py
"""

import os
import json
import urllib.request
import psycopg2

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://attacksim:attacksim_dev_only@localhost:5432/attacksim"
)

STIX_URL = (
    "https://raw.githubusercontent.com/mitre/cti/master/"
    "enterprise-attack/enterprise-attack.json"
)
LOCAL_PATH = os.path.join(os.path.dirname(__file__), "enterprise-attack.json")


def fetch_bundle():
    if not os.path.exists(LOCAL_PATH):
        print(f"[+] Downloading ATT&CK STIX bundle...")
        urllib.request.urlretrieve(STIX_URL, LOCAL_PATH)
    with open(LOCAL_PATH) as f:
        return json.load(f)


def get_attck_id(obj):
    for ref in obj.get("external_references", []):
        if ref.get("source_name") == "mitre-attack":
            return ref.get("external_id")
    return None


def main():
    bundle = fetch_bundle()
    objects = bundle["objects"]

    techniques, mitigations, relationships = [], [], []
    id_to_attck = {}

    for obj in objects:
        attck_id = get_attck_id(obj)
        if attck_id:
            id_to_attck[obj["id"]] = attck_id

        if obj.get("type") == "attack-pattern" and not obj.get("revoked"):
            if not attck_id:
                continue
            phases = obj.get("kill_chain_phases", [])
            tactic = phases[0]["phase_name"].replace("-", " ").title() if phases else ""
            techniques.append((attck_id, obj.get("name"), tactic, obj.get("description", "")[:2000]))

        elif obj.get("type") == "course-of-action":
            if not attck_id:
                continue
            mitigations.append((attck_id, obj.get("name"), obj.get("description", "")[:2000]))

        elif obj.get("type") == "relationship" and obj.get("relationship_type") == "mitigates":
            relationships.append((obj["source_ref"], obj["target_ref"]))

    conn = psycopg2.connect(DATABASE_URL)
    with conn.cursor() as cur:
        print(f"[+] Inserting {len(techniques)} techniques...")
        for t in techniques:
            cur.execute(
                "INSERT INTO attck_techniques VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING", t
            )

        print(f"[+] Inserting {len(mitigations)} mitigations...")
        for m in mitigations:
            cur.execute(
                "INSERT INTO attck_mitigations VALUES (%s,%s,%s) ON CONFLICT DO NOTHING", m
            )

        print(f"[+] Inserting technique-mitigation mappings...")
        count = 0
        for source_ref, target_ref in relationships:
            mid = id_to_attck.get(source_ref)
            tid = id_to_attck.get(target_ref)
            if mid and tid:
                cur.execute(
                    "INSERT INTO technique_mitigation_map VALUES (%s,%s) ON CONFLICT DO NOTHING",
                    (tid, mid),
                )
                count += 1
        print(f"    {count} mappings inserted")

    conn.commit()
    print("[+] Done.")


if __name__ == "__main__":
    main()
