# PulseOps AI — Build Prompts

**Project:** Intelligent Observability & Event Watchdog (Project 3)  
**Status:** ✅ Submission-ready  
**Reference:** [architecture.md](./architecture.md) · [README.md](./README.md) · [presentation.md](./presentation.md)

---

## How to Use

Send prompts **in order**. Each prompt is self-contained. Read `architecture.md` before coding.

| # | Prompt | Scope |
|---|--------|-------|
| 1 | Architecture | System design only — no code |
| 2 | Foundation & Data | Scaffold, DB, logs, metrics |
| 3 | Intelligence Pipeline | Anomaly detection, alerts, AI, webhooks |
| 4 | Dashboard | React UI wired to APIs |
| 5 | Submission | Seed data, docs, Docker demo |

---

## Prompt 1 — Architecture

```
Lead Architect Mode: Design PulseOps AI (Project 3 — Intelligent Observability & Event Watchdog).

Deliver architecture.md only (no code):
- Executive summary and design principles
- Component diagram and folder structure
- PostgreSQL schema: logs, alerts, incidents, service_health, webhook_events
- Service layer design (ingestion, detection, incidents, AI, webhooks, metrics)
- REST API design under /api/v1
- Sequence diagrams: ingest → detect → alert → AI → webhook → dashboard
- MVP roadmap and scalability roadmap
- Environment variables reference

Constraints: API-first, clean architecture, repository pattern, async-first, OpenAI-compatible AI provider.
```

**Output:** `architecture.md`

---

## Prompt 2 — Foundation & Data Layer

```
Implement PulseOps AI foundation and data pipeline per architecture.md.

INFRASTRUCTURE
- Monorepo: backend/ (FastAPI) + frontend/ (React/Vite/TS/Tailwind scaffold)
- docker-compose.yml: postgres, api, frontend
- Backend: config, logging (structlog), exceptions, middleware (request ID), DI (deps.py)
- SQLAlchemy 2.0 async + Alembic migrations
- GET /health, GET /ready
- .env.example, README skeleton, Makefile

DATABASE (v2 production schema)
- Models: service_health, logs, alerts, incidents, webhook_events
- UUID PKs, audit fields, soft delete, indexes, CHECK constraints
- Migration 002 + docs/database-schema.md ER diagram

LOG INGESTION — POST /api/v1/logs, POST /api/v1/logs/batch
- Payload: { service, level, message, source, metadata }
- Domain validation, LogIngestionService, LogRepository, ServiceRepository.upsert_by_name()
- Structured logging, unit + integration tests

LOG RETRIEVAL — GET /api/v1/logs
- Filters: service, level, from, to | Pagination: page, size | Sort: asc/desc
- LogRetrievalService, optimized repository queries, OpenAPI examples

METRICS ENGINE — GET /api/v1/metrics, GET /api/v1/metrics/trends
- MetricsService, domain/metrics/calculator.py, MetricsRepository (SQL aggregations)
- InMemoryMetricsCache (Redis-ready protocol)
- Returns: logs/min, errors/min, health score, error %, anomaly score
```

**Key paths:** `app/services/log_ingestion_service.py` · `app/services/metrics_service.py` · `app/repositories/`

---

## Prompt 3 — Intelligence Pipeline

```
Implement anomaly detection and the core business workflow per architecture.md.

ANOMALY DETECTION
- Detectors in app/domain/detection/: MovingAverage, ZScore, ErrorSpike
- AnomalyEngine (composite aggregator) → { anomaly, severity, score }
- AnomalyService + replaceable AnomalyAIEngine protocol
- POST/GET /api/v1/anomalies/detect
- Unit tests for all detectors and engine

ALERT WORKFLOW (when score ≥ ANOMALY_SCORE_THRESHOLD)
1. Create alert record
2. Fire simulated webhook → webhook_events
3. Create incident linked to alert
4. Generate AI analysis (summary, root cause, severity, remediation)

SERVICES
- AlertService orchestrates: anomaly → alert → webhook → incident → AI
- AnalysisService with AIProvider abstraction (OpenAI-compatible httpx client)
- WebhookService with WEBHOOK_SIMULATION_MODE
- Auto-trigger on ERROR log ingest (WORKFLOW_AUTO_TRIGGER)

APIs
- GET /api/v1/alerts, POST /api/v1/alerts/test
- GET/PATCH /api/v1/incidents, GET /api/v1/incidents/{id}, POST .../analyze
- POST /api/v1/ai/analyze
- GET /api/v1/webhooks/events, POST /api/v1/webhooks/test

Config via env: ANOMALY_SCORE_THRESHOLD, AI_PROVIDER_*, WEBHOOK_*, DETECTION_*.
No hardcoded secrets. Graceful AI fallback when provider unavailable.
```

**Key paths:** `app/services/alert_service.py` · `app/services/anomaly_service.py` · `app/infrastructure/ai/`

---

## Prompt 4 — Dashboard

```
Build the complete React dashboard per architecture.md.

STACK: React, TypeScript, TailwindCSS, Recharts, React Router

PAGES
- Dashboard — stat cards, error trend chart, alert timeline, recent incidents, service health grid
- Logs — filterable paginated log explorer
- Alerts — list with severity/status badges, link to incidents
- Incidents — table + detail page with AI analysis panel

DASHBOARD WIDGETS (wire to live APIs)
- Total Logs, Error Count, Alert Count, Service Health Score
- Error Trend Chart ← GET /api/v1/metrics/trends
- Alert Timeline ← GET /api/v1/alerts
- Recent Incidents ← GET /api/v1/incidents

REQUIREMENTS
- api/client.ts typed wrappers for all endpoints
- Clean modern dark UI suitable for demo presentation
- Loading/error/empty states
- Do not over-engineer — MVP-focused components only
```

**Key paths:** `frontend/src/pages/` · `frontend/src/hooks/useDashboard.ts` · `frontend/src/api/client.ts`

---

## Prompt 5 — Submission & Demo

```
Prepare PulseOps AI for final submission.

DOCKER
- Verify docker-compose up runs postgres + api + frontend with healthchecks
- API entrypoint runs Alembic migrations on start
- Makefile targets: up, down, seed, demo, test, health

SAMPLE DATA
- scripts/sample_data.py: generate_normal_logs, generate_warning_logs, generate_error_spike_logs
- scripts/seed.py: ingest demo data via API, trigger alert workflow for 2+ services

DOCUMENTATION
- README.md: architecture overview, setup, API table, AI workflow, screenshot placeholders
- presentation.md: 8 slides (Problem, Solution, Architecture, AI Detection, Alerting, Dashboard, Demo Results, Future)
- SUBMISSION_REVIEW.md: gaps, known bugs, demo checklist

VERIFY
- make demo → dashboard populated with logs, alerts, incidents, charts
- pytest via docker compose run --rm --entrypoint pytest api -v
```

**Demo:** `make demo` → http://localhost:5173 · http://localhost:8000/docs

---

## Agent Rules

1. Read `architecture.md` first — source of truth
2. Thin routers · fat services · repository pattern
3. Async everywhere (`AsyncSession`, `httpx.AsyncClient`)
4. Pydantic v2 · structured logging · env-based config
5. Minimal scope — implement only what the prompt asks

---

## Build Tracker

| Phase | Status |
|-------|--------|
| 1 Architecture | ✅ |
| 2 Foundation & Data | ✅ |
| 3 Intelligence Pipeline | ✅ |
| 4 Dashboard | ✅ |
| 5 Submission & Demo | ✅ |

---

## Quick Reference

| What | Where |
|------|-------|
| Architecture | [architecture.md](./architecture.md) |
| Database ER | [docs/database-schema.md](./docs/database-schema.md) |
| Alert workflow | `backend/app/services/alert_service.py` |
| Anomaly engine | `backend/app/domain/detection/` |
| Metrics | `backend/app/services/metrics_service.py` |
| Dashboard | `frontend/src/pages/Dashboard.tsx` |
| Seed script | `backend/scripts/seed.py` |
| Slides | [presentation.md](./presentation.md) |
| Review notes | [SUBMISSION_REVIEW.md](./SUBMISSION_REVIEW.md) |
