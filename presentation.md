# PulseOps AI — Presentation (8 Slides)

**Project 3: Intelligent Observability & Event Watchdog**

---

## Slide 1 — Problem

Modern distributed systems generate massive log volumes. Teams struggle to:

- Detect error spikes before users are impacted
- Correlate anomalies across services manually
- Respond quickly without automated triage and remediation guidance

Traditional monitoring shows *what* broke, but not *why* or *what to do next*.

---

## Slide 2 — Solution

**PulseOps AI** is an AI-powered observability platform that:

1. Ingests structured logs via REST API
2. Detects anomalies using statistical algorithms (moving average, z-score, error spike)
3. Escalates to alerts, webhooks, and incidents automatically
4. Generates AI incident analysis (summary, root cause, remediation)
5. Visualizes health on a real-time React dashboard

Single stack: FastAPI + PostgreSQL + React — Docker-ready for demo and evaluation.

---

## Slide 3 — Architecture

```
┌─────────────┐     ┌──────────────────────────────────────┐
│ React       │────▶│ FastAPI API Layer                    │
│ Dashboard   │     │  /logs  /metrics  /alerts  /incidents│
└─────────────┘     └──────────────┬───────────────────────┘
                                   │
                    ┌──────────────▼───────────────────────┐
                    │ Service Layer                        │
                    │ LogIngestion · Anomaly · Alert · AI  │
                    └──────────────┬───────────────────────┘
                                   │
                    ┌──────────────▼───────────────────────┐
                    │ PostgreSQL                           │
                    │ logs · alerts · incidents · webhooks │
                    └──────────────────────────────────────┘
```

**Principles:** Clean architecture, repository pattern, async-first, OpenAPI-documented.

Full design: [architecture.md](./architecture.md)

---

## Slide 4 — AI Detection Flow

```
Historical Logs (time buckets)
        │
        ▼
┌───────────────────┐
│ AnomalyEngine     │
│ · Moving Average  │
│ · Z-Score         │
│ · Error Spike     │
└─────────┬─────────┘
          │ score ≥ threshold?
          ▼
   { anomaly, severity, score }
```

- Modular detectors — each algorithm is independently testable
- Composite scoring aggregates detector results
- Threshold configurable via `ANOMALY_SCORE_THRESHOLD`

---

## Slide 5 — Alerting Flow

When anomaly score exceeds threshold:

```
Anomaly Detected
      │
      ├─▶ Create Alert (alerts table)
      │
      ├─▶ Fire Webhook (simulated by default → webhook_events)
      │
      ├─▶ Create Incident (linked to alert)
      │
      └─▶ AI Analysis (OpenAI-compatible provider)
            → summary, root cause, severity, remediation
```

Triggered automatically on ERROR log ingest, or manually via `POST /api/v1/alerts/test`.

---

## Slide 6 — Dashboard

**Pages:** Dashboard · Logs · Alerts · Incidents

| Widget | Data Source |
|--------|-------------|
| Total Logs | `GET /api/v1/metrics` |
| Error Count | Platform metrics snapshot |
| Alert Count | `GET /api/v1/alerts` |
| Health Score | Computed health score (0–100) |
| Error Trend | `GET /api/v1/metrics/trends` (Recharts) |
| Alert Timeline | Alert `fired_at` aggregation |
| Recent Incidents | `GET /api/v1/incidents` |

Tech: React · TypeScript · TailwindCSS · Recharts

> Screenshot placeholders: [docs/screenshots/](./docs/screenshots/)

---

## Slide 7 — Demo Results

After `make demo` (Docker + seed script):

| Metric | Expected |
|--------|----------|
| Services registered | 3 (auth, payments, notifications) |
| Log events ingested | ~150+ (INFO, WARN, ERROR spike) |
| Alerts created | 2+ (via test workflow) |
| Incidents with AI analysis | Yes (fallback if no API key) |
| Webhook events | Simulated deliveries logged |
| Dashboard | Live charts and stat cards |

**Live URLs:** API `http://localhost:8000/docs` · Dashboard `http://localhost:5173`

---

## Slide 8 — Future Improvements

| Area | Enhancement |
|------|-------------|
| Detection | ML-based seasonality, multi-signal correlation |
| AI | Streaming analysis, RAG over historical incidents |
| Webhooks | Endpoint registry UI, retry worker, HMAC signing |
| Scale | Redis cache, Kafka ingestion, horizontal API replicas |
| Security | JWT auth, RBAC, audit log export |
| Ops | Prometheus metrics, Grafana dashboards, PagerDuty integration |

MVP delivers end-to-end observability workflow; production hardening is the natural next phase.

---

*PulseOps AI — Built for Project 3 submission.*
