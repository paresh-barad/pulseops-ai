# PulseOps AI

**Intelligent Observability & Event Watchdog** — AI-powered log ingestion, anomaly detection, incident analysis, and service health visualization.

[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](./docker-compose.yml)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](./backend)
[![React](https://img.shields.io/badge/React-TypeScript-61DAFB?logo=react&logoColor=black)](./frontend)

---

## Architecture Overview

PulseOps AI follows **clean architecture** with async FastAPI services, PostgreSQL persistence, and a React dashboard.

```
Clients → FastAPI (/api/v1) → Services → Repositories → PostgreSQL
                ↓
         AI Provider (OpenAI-compatible)
         Webhook Dispatcher (simulation mode)
```

| Layer | Responsibility |
|-------|----------------|
| **API** | Thin routers — logs, metrics, anomalies, alerts, incidents, AI, webhooks |
| **Services** | Business logic — ingestion, anomaly detection, alert workflow, analysis |
| **Domain** | Detection algorithms, metrics calculator, validation rules |
| **Infrastructure** | SQLAlchemy repos, AI client, webhook dispatcher, cache |

**Full design:** [architecture.md](./architecture.md) · **Database:** [docs/database-schema.md](./docs/database-schema.md) · **Slides:** [presentation.md](./presentation.md)

---

## Quick Start (Docker)

### Prerequisites

- Docker 24+ and Docker Compose v2

### 1. Clone and configure

```bash
cp .env.example .env
# Optional: set AI_PROVIDER_API_KEY for live LLM analysis
```

### 2. Start all services

```bash
docker compose up --build
# Or detached: make up
```

| Service | URL |
|---------|-----|
| **Dashboard** | http://localhost:5173 |
| **API** | http://localhost:8000 |
| **OpenAPI** | http://localhost:8000/docs |
| **Health** | http://localhost:8000/health |

### 3. Seed demo data

```bash
# After services are healthy (wait ~15s)
make seed

# Or one-shot seed container
make seed-profile
# Full demo: make demo  (up + seed)
```

### 4. Explore

- Open the **Dashboard** — live metrics, error trends, alerts, incidents
- Visit **Logs**, **Alerts**, **Incidents** pages in the sidebar
- Try `POST /api/v1/alerts/test` in Swagger UI

---

## Docker Services

| Container | Image | Port | Description |
|-----------|-------|------|-------------|
| `pulseops-postgres` | postgres:16-alpine | 5432 | Primary database |
| `pulseops-api` | backend Dockerfile | 8000 | FastAPI + Alembic migrations on start |
| `pulseops-frontend` | frontend Dockerfile | 5173 | Vite dev server (React) |
| `pulseops-seed` | backend (profile) | — | One-shot demo seeder |

```bash
make up        # Start stack (detached)
make down      # Stop stack
make logs      # Tail logs
make migrate   # Run Alembic manually
make test      # Run pytest in Docker
make health    # Curl health endpoints
```

---

## AI Workflow

When an anomaly score exceeds `ANOMALY_SCORE_THRESHOLD` (default **70**):

1. **Detect** — `AnomalyEngine` runs moving average, z-score, and error spike detectors
2. **Alert** — Record created in `alerts` table
3. **Webhook** — Simulated delivery logged to `webhook_events`
4. **Incident** — Escalated and linked to the alert
5. **Analyze** — OpenAI-compatible provider returns JSON:
   - Incident summary
   - Root cause hypothesis
   - Severity
   - Remediation steps

Without an API key, the system uses a **graceful fallback** analysis so the demo always works.

**Trigger paths:**
- Automatic — ERROR/FATAL log ingest (`WORKFLOW_AUTO_TRIGGER=true`)
- Manual — `POST /api/v1/alerts/test` with `{"service": "auth-service", "force": true}`
- On-demand — `POST /api/v1/ai/analyze`

---

## API Endpoints

Base path: `/api/v1` (unless noted)

### Health

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Liveness |
| GET | `/ready` | Readiness (DB check) |

### Logs

| Method | Path | Description |
|--------|------|-------------|
| POST | `/logs` | Ingest single log event |
| POST | `/logs/batch` | Batch ingest (up to 500) |
| GET | `/logs` | Paginated retrieval (service, level, date filters) |

### Metrics

| Method | Path | Description |
|--------|------|-------------|
| GET | `/metrics` | Platform + per-service snapshot |
| GET | `/metrics/trends` | Time-bucketed trends for charts |

### Anomalies

| Method | Path | Description |
|--------|------|-------------|
| POST | `/anomalies/detect` | Detect from historical buckets |
| GET | `/anomalies/detect?service=` | Detect from stored logs |

### Alerts & Incidents

| Method | Path | Description |
|--------|------|-------------|
| GET | `/alerts` | List alerts |
| POST | `/alerts/test` | Run full escalation pipeline (demo) |
| GET | `/incidents` | List incidents |
| GET | `/incidents/{id}` | Detail + AI analysis + related logs |
| PATCH | `/incidents/{id}` | Update status |
| POST | `/incidents/{id}/analyze` | Re-run AI analysis |

### AI & Webhooks

| Method | Path | Description |
|--------|------|-------------|
| POST | `/ai/analyze` | Generate AI incident analysis |
| GET | `/webhooks/events` | Webhook delivery history |
| POST | `/webhooks/test` | Test incident webhook |

**Example — ingest a log:**

```bash
curl -X POST http://localhost:8000/api/v1/logs \
  -H "Content-Type: application/json" \
  -d '{
    "service": "auth-service",
    "level": "ERROR",
    "message": "database connection timeout",
    "source": "backend",
    "metadata": {}
  }'
```

---

## Dashboard Screenshots

> Add screenshots to `docs/screenshots/` before submission.

| Screenshot | Description |
|------------|-------------|
| ![Dashboard placeholder](./docs/screenshots/dashboard-overview.png) | Main dashboard — stat cards, error trend, alert timeline |
| ![Logs placeholder](./docs/screenshots/logs-page.png) | Logs explorer |
| ![Alerts placeholder](./docs/screenshots/alerts-page.png) | Alerts page |
| ![Incidents placeholder](./docs/screenshots/incidents-detail.png) | Incident detail with AI analysis |

*Replace placeholder paths with actual PNG captures after running `make demo`.*

---

## Sample Data Generator

The seed pipeline uses `backend/scripts/sample_data.py`:

| Generator | Purpose |
|-----------|---------|
| `generate_normal_logs()` | INFO-level healthy traffic |
| `generate_warning_logs()` | WARN-level elevated signals |
| `generate_error_spike_logs()` | Concentrated ERROR burst for anomaly detection |
| `build_demo_dataset()` | Full 24h demo across 3 services |

```bash
# Run seed manually
docker compose exec api python -m scripts.seed

# Environment
API_BASE_URL=http://localhost:8000  # default inside api container
```

---

## Project Structure

```
pulseops-ai/
├── backend/
│   ├── app/              # FastAPI application
│   │   ├── api/          # Route handlers
│   │   ├── services/     # Business logic
│   │   ├── repositories/ # Data access
│   │   ├── domain/       # Detection & metrics rules
│   │   └── models/       # SQLAlchemy ORM
│   ├── alembic/          # Migrations
│   ├── scripts/          # entrypoint.sh, seed.py, sample_data.py
│   └── tests/
├── frontend/             # React + Vite dashboard
├── docs/                 # Database schema, screenshots
├── docker-compose.yml
├── architecture.md
├── presentation.md
└── prompts.md            # Build phase tracker
```

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | (see .env.example) | PostgreSQL async URL |
| `CORS_ORIGINS` | localhost:5173 | Allowed frontend origins |
| `VITE_API_BASE_URL` | http://localhost:8000 | Frontend API target |
| `AI_ENABLED` | true | Enable AI analysis |
| `AI_PROVIDER_BASE_URL` | OpenAI API | Compatible provider URL |
| `AI_PROVIDER_API_KEY` | (empty) | Provider API key |
| `ANOMALY_SCORE_THRESHOLD` | 70 | Alert escalation threshold |
| `WORKFLOW_AUTO_TRIGGER` | true | Auto-detect on error logs |
| `WEBHOOK_SIMULATION_MODE` | true | Skip real HTTP webhooks |

Full list: [.env.example](./.env.example)

---

## Local Development (without Docker)

**Backend:**

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

**Frontend:**

```bash
cd frontend
npm install
npm run dev
```

**Tests:**

```bash
docker compose run --rm --entrypoint pytest api -v
```

---

## Submission Review

See [SUBMISSION_REVIEW.md](./SUBMISSION_REVIEW.md) for known gaps, bugs, and cleanup notes.

---

## License

MIT — see [LICENSE](./LICENSE) if present, or specify per course requirements.
