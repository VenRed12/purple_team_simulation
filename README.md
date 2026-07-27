# ATT&CK Simulation & Analytics Platform

A self-built adversary emulation engine that runs a scripted attack chain
against OWASP Juice Shop, logs every attempt mapped to MITRE ATT&CK, and
surfaces analytics + mitigation guidance on a React dashboard.

```
┌────────────────────────────────────────────────────────────────┐
│  React Dashboard (Vite, port 5173)                             │
│  Kill chain · Metrics · Coverage chart · Mitigation cards      │
└──────────────────────────┬─────────────────────────────────────┘
                           │ /api/*  (Vite proxy)
┌──────────────────────────▼─────────────────────────────────────┐
│  FastAPI Backend (port 8000)                                   │
│  /api/runs  /api/analytics/heatmap  /api/mitigations/{tid}    │
└───────────┬──────────────────────────┬──────────────────────────┘
            │ SQL                      │ HTTP POST /trigger
┌───────────▼───────────┐  ┌──────────▼──────────────────────────┐
│  PostgreSQL (port 5432)│  │  Attack Engine (internal port 8001) │
│  campaign_runs         │  │  T1110 Brute Force                  │
│  attack_attempts       │  │  T1190 SQL Injection                │
│  attck_techniques      │  │  T1213 IDOR                         │
│  attck_mitigations     │◄─┤  → logs results to Postgres         │
│  technique_mitigation_map  └─────────────────────────────────────┘
└───────────────────────┘
          ▲ target (isolated network)
┌─────────┴───────────────────────────────────────────────────────┐
│  OWASP Juice Shop (port 3000)                                   │
│  Intentionally vulnerable training app — never a real target    │
└─────────────────────────────────────────────────────────────────┘
```

---

## ⚠️ Scope & safety

- **Target**: OWASP Juice Shop — an intentionally vulnerable app built
  *specifically* to be exploited for security education. Never a real system.
- **Network isolation**: `docker-compose.yml` uses `internal: true` on the
  Docker bridge network. Containers have **no route to the internet**.
  Only your host `localhost` reaches them via the explicit `127.0.0.1` bindings.
- This project demonstrates adversary emulation methodology in a controlled
  sandbox — not a tool for use against systems you don't own and have
  explicit written authorization to test.

---

## Prerequisites

- Docker + Docker Compose
- Python 3.11+ (for the one-time STIX loader; optional if you skip mitigations)
- Node.js 18+ + npm (for the dashboard)

---

## Setup (step by step)

### 1. Start all backend services

```bash
docker compose up -d --build
```

This brings up:
- **Juice Shop** on `localhost:3000`
- **PostgreSQL** on `localhost:5432` (schema auto-loaded from `db_init/schema.sql`)
- **Attack engine** (trigger API on internal port 8001)
- **FastAPI backend** on `localhost:8000`

Wait ~15 seconds for Juice Shop to finish starting before running an attack.

### 2. Load MITRE ATT&CK reference data *(one-time)*

This populates the `attck_techniques`, `attck_mitigations`, and
`technique_mitigation_map` tables from MITRE's publicly published STIX bundle.
Required for mitigation cards to appear on the dashboard.

```bash
cd attack-engine
pip install psycopg2-binary
DATABASE_URL=postgresql://attacksim:attacksim_dev_only@localhost:5432/attacksim \
  python attck_data/load_attck_data.py
cd ..
```

*(Downloads ~10MB enterprise-attack.json from MITRE's GitHub on first run,
caches it locally for subsequent runs.)*

### 3. Start the dashboard

```bash
cd dashboard
npm install
npm run dev
```

Open **http://localhost:5173**

### 4. Run an attack campaign

Either click **"Run Campaign"** on the dashboard, or trigger it directly:

```bash
curl -X POST http://localhost:8000/api/runs/trigger
```

The attack chain runs in ~5 seconds. The dashboard auto-refreshes every 3 seconds
to pick up results. You'll see the kill chain, metrics, coverage chart, and
mitigation cards populate.

To run the chain directly from CLI (bypasses the API trigger):

```bash
docker compose exec attack-engine python main.py
```

---

## What the attack chain does

Three techniques run in sequence against Juice Shop's known-vulnerable endpoints:

| Step | Technique | ATT&CK ID | Tactic | What it does |
|------|-----------|-----------|--------|--------------|
| 1 | Brute Force: Password Guessing | T1110 | Credential Access | Tries a common credential list against `/rest/user/login` — Juice Shop's admin password (`admin123`) appears in the top 10 guesses |
| 2 | SQL Injection Login Bypass | T1190 | Initial Access | Injects `' OR 1=1--` into the email field, short-circuiting the WHERE clause and issuing an auth token without any password |
| 3 | IDOR Basket Access | T1213 | Collection | Uses the authenticated session to probe integer basket IDs — `/rest/basket/2`, `/rest/basket/3`, etc. — with no server-side ownership check |

The chain is defined in `attack-engine/campaigns/juiceshop_full_chain.yaml`.
T1190 is marked `continue_on_failure: false` — if the SQLi bypass fails, there
is no auth token and the IDOR step cannot run.

---

## Dashboard panels

**Metrics row** — total techniques, success rate, wall-time duration, and the
highest severity finding in the run.

**Kill chain** — ATT&CK tactic stages in canonical Enterprise order, showing
each technique as a card with its ID, name, severity badge
(Critical / High / Medium / Low / Resistant), attempts count, and timing.
Hover a card to see the full response signal.

**Attack Coverage chart** — grouped bar chart of success vs. resisted counts
*per technique across all runs*. Shows whether repeated runs change the results
(they won't against Juice Shop, but will once you add defenses or vary payloads).

**Findings & Mitigations** — for each technique that succeeded, shows the
finding detail (payload class, evidence, timing) and up to 4 ATT&CK M-series
mitigations pulled from the reference tables.

---

## Adding a new technique

1. Create `attack-engine/techniques/tXXXX_your_technique.py` subclassing
   `AttackTechnique` and returning an `AttemptResult`.
2. Add an entry to `attack-engine/campaigns/juiceshop_full_chain.yaml`.

That's the entire change. The orchestrator dynamically imports whatever the
YAML lists, and the backend/dashboard handle any new technique_id automatically.

Juice Shop has ~100 documented challenges covering XSS, broken access control,
SSRF, JWT manipulation, and more — each is a candidate for a new technique module.

---

## Project structure

```
attack-sim-platform/
├── docker-compose.yml
├── db_init/
│   └── schema.sql                   # auto-loaded by Postgres on first boot
├── attack-engine/
│   ├── api.py                       # FastAPI trigger wrapper (runs on port 8001)
│   ├── main.py                      # campaign orchestrator (CLI entry point)
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── core/
│   │   ├── attack_base.py           # AttackTechnique ABC + AttemptResult dataclass
│   │   ├── session.py               # HTTP session wrapper
│   │   └── logger.py                # Postgres run/attempt logger
│   ├── techniques/
│   │   ├── t1110_brute_force.py
│   │   ├── t1190_sqli_exploit.py
│   │   └── t1213_idor_basket.py
│   ├── campaigns/
│   │   └── juiceshop_full_chain.yaml
│   └── attck_data/
│       └── load_attck_data.py       # one-time MITRE STIX importer
├── backend/
│   ├── main.py                      # FastAPI app + CORS
│   ├── database.py                  # SQLAlchemy engine + session
│   ├── models.py                    # ORM models
│   ├── Dockerfile
│   ├── requirements.txt
│   └── routers/
│       ├── runs.py                  # GET /runs, GET /runs/{id}, POST /runs/trigger
│       ├── analytics.py             # GET /analytics/heatmap
│       └── mitigations.py           # GET /mitigations/{technique_id}
└── dashboard/
    ├── package.json
    ├── vite.config.ts               # proxy /api → localhost:8000
    ├── tsconfig.json
    ├── index.html
    └── src/
        ├── main.tsx
        ├── App.tsx
        ├── index.css                # design tokens + all component styles
        ├── api.ts                   # typed fetch helpers
        ├── components/
        │   ├── MetricsRow.tsx       # 4-card stats summary
        │   ├── KillChainView.tsx    # ATT&CK tactic flow diagram
        │   ├── AttckHeatmap.tsx     # recharts coverage chart
        │   └── MitigationCards.tsx  # per-technique ATT&CK M-series cards
        └── pages/
            └── Dashboard.tsx        # main layout, run selector, live polling
```

---

## Stopping / resetting

```bash
# Stop all containers
docker compose down

# Stop and wipe the database (next start re-initialises schema)
docker compose down -v
```
