# PulseOps AI — Intelligent Observability & Event Watchdog

**Project 3 · Architecture Document**  
**Version:** 1.0  
**Status:** MVP complete — submission-ready (June 2026)

---

## 1. Executive Summary

PulseOps AI is a production-ready, API-first observability platform that ingests structured log events, detects anomalies and error spikes in near real time, generates AI-driven incident analysis, dispatches simulated webhook alerts, and visualizes service health trends through a React dashboard.

The system follows **clean architecture** principles with clear boundaries between delivery (HTTP/WebSocket), application (services), domain (entities & rules), and infrastructure (persistence, AI, webhooks). All I/O is **async-first**. Cross-cutting concerns—configuration, structured logging, dependency injection, and OpenAPI documentation—are first-class.

### Core Capabilities

| Capability | Description |
|---|---|
| Log ingestion | Batch and single-event ingestion with validation, deduplication, and service attribution |
| Anomaly detection | Statistical baseline + threshold rules for error spikes and volume anomalies |
| AI incident analysis | OpenAI-compatible LLM summarization, root-cause hypotheses, and remediation suggestions |
| Webhook alerts | Configurable outbound webhook simulation with delivery logs and retry semantics |
| Health visualization | Time-series dashboards for error rates, latency proxies, and incident timelines |

### Design Principles

- **API-first:** OpenAPI is the contract; frontend and integrations consume the same REST surface.
- **Repository pattern:** Data access is abstracted; services depend on interfaces, not SQL.
- **Service layer:** Business logic lives in services; routers are thin adapters.
- **Dependency injection:** FastAPI `Depends()` wires repositories, services, and clients.
- **Async-first:** SQLAlchemy 2.0 async sessions, `httpx` for outbound calls, background tasks for non-blocking work.
- **Structured logging:** JSON logs with correlation IDs propagated from ingestion through alerts.
- **12-factor config:** All secrets and provider settings via environment variables.

---

## 2. System Architecture

### 2.1 High-Level Component Diagram

```mermaid
flowchart TB
    subgraph Clients
        FE[React Dashboard]
        AGENT[Log Shippers / Agents]
        WH_CONSUMER[Webhook Receivers]
    end

    subgraph PulseOps["PulseOps AI Platform"]
        API[FastAPI Gateway]
        
        subgraph Application Layer
            LS[LogIngestionService]
            DS[DetectionService]
            IS[IncidentService]
            AS[AnalysisService]
            WS[WebhookService]
            HS[HealthMetricsService]
        end

        subgraph Domain
            ENT[Entities & Value Objects]
            RULES[Detection Rules Engine]
        end

        subgraph Infrastructure
            REPO[Repositories]
            AI[AI Provider Client]
            WH[Webhook Dispatcher]
            WORKER[Background Worker]
        end

        DB[(PostgreSQL)]
    end

    FE -->|REST / SSE| API
    AGENT -->|POST /logs| API
    API --> LS & DS & IS & AS & WS & HS
    LS & DS & IS --> REPO
    AS --> AI
    WS --> WH
    WH -->|simulated POST| WH_CONSUMER
    REPO --> DB
    DS --> WORKER
    WORKER --> IS & AS & WS
```

### 2.2 Layered Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  Delivery Layer (FastAPI)                                   │
│  routers · middleware · exception handlers · OpenAPI        │
├─────────────────────────────────────────────────────────────┤
│  Application Layer (Services)                               │
│  orchestration · transactions · domain workflow             │
├─────────────────────────────────────────────────────────────┤
│  Domain Layer                                               │
│  entities · enums · detection algorithms · invariants       │
├─────────────────────────────────────────────────────────────┤
│  Infrastructure Layer                                       │
│  SQLAlchemy repos · Alembic · httpx · AI client · logging   │
└─────────────────────────────────────────────────────────────┘
         Dependencies point inward only (Clean Architecture)
```

### 2.3 Runtime Topology (Docker Compose)

```mermaid
flowchart LR
    subgraph compose["docker-compose"]
        WEB[frontend:5173]
        API_SVC[api:8000]
        PG[(postgres:5432)]
        REDIS[(redis:6379 optional MVP+1)]
    end

    WEB --> API_SVC
    API_SVC --> PG
    API_SVC -.-> REDIS
```

| Service | Image / Build | Purpose |
|---|---|---|
| `postgres` | `postgres:16-alpine` | Primary datastore |
| `api` | Multi-stage Python 3.12 | FastAPI application |
| `frontend` | Node build → nginx or Vite dev | React dashboard |
| `redis` *(Phase 2)* | `redis:7-alpine` | Job queue, rate limiting, cache |

### 2.4 Request Flow Overview

1. **Ingest:** Client POSTs log events → validation → persist → enqueue detection job (sync MVP, async Phase 2).
2. **Detect:** Detection service aggregates recent windows per service → evaluates rules → creates `Incident` if triggered.
3. **Analyze:** Analysis service gathers context logs → calls AI provider → stores `IncidentAnalysis`.
4. **Alert:** Webhook service resolves active endpoints → simulates delivery → records `WebhookDelivery`.
5. **Visualize:** Dashboard polls/streams metrics and incident data via REST.

### 2.5 Cross-Cutting Concerns

| Concern | Implementation |
|---|---|
| Configuration | Pydantic Settings (`BaseSettings`) loaded from `.env` |
| DI | FastAPI `Depends`, factory functions in `app/core/deps.py` |
| Logging | `structlog` JSON formatter; `X-Request-ID` middleware |
| Errors | Unified `AppException` hierarchy → RFC 7807-style JSON errors |
| Migrations | Alembic autogenerate from SQLAlchemy models |
| Health checks | `GET /health`, `GET /ready` (DB connectivity) |
| CORS | Configurable origins for frontend dev/prod |

### 2.6 AI Provider Integration

OpenAI-compatible API (OpenAI, Azure OpenAI, Ollama, LiteLLM proxy):

| Env Variable | Purpose |
|---|---|
| `AI_PROVIDER_BASE_URL` | Base URL for chat completions |
| `AI_PROVIDER_API_KEY` | Bearer token (optional for local providers) |
| `AI_MODEL` | Model identifier (e.g. `gpt-4o-mini`) |
| `AI_MAX_TOKENS` | Response token cap |
| `AI_TIMEOUT_SECONDS` | httpx timeout |
| `AI_ENABLED` | Feature flag to skip AI in dev/test |

The `AIClient` interface abstracts `complete(prompt, context) -> AnalysisResult` so the provider is swappable without touching services.

---

## 3. Folder Structure

```
pulseops-ai/
├── docker-compose.yml
├── docker-compose.override.yml      # local dev overrides
├── .env.example
├── README.md
├── architecture.md                  # this document
├── prompts.md                       # build prompts & phase tracker
│
├── backend/
│   ├── Dockerfile
│   ├── pyproject.toml               # or requirements.txt + poetry
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/
│   └── app/
│       ├── main.py                  # FastAPI app factory
│       ├── core/
│       │   ├── config.py            # Settings
│       │   ├── deps.py              # DI providers
│       │   ├── logging.py           # structlog setup
│       │   ├── exceptions.py
│       │   └── middleware.py        # request ID, timing
│       ├── domain/
│       │   ├── entities/            # dataclasses / pydantic domain models
│       │   ├── enums.py
│       │   ├── detection/           # pure detection algorithms
│       │   └── value_objects.py
│       ├── schemas/                 # Pydantic v2 request/response DTOs
│       │   ├── logs.py
│       │   ├── incidents.py
│       │   ├── webhooks.py
│       │   ├── metrics.py
│       │   └── common.py
│       ├── repositories/
│       │   ├── base.py
│       │   ├── interfaces.py        # Protocol / ABC definitions
│       │   ├── log_repository.py
│       │   ├── incident_repository.py
│       │   ├── webhook_repository.py
│       │   └── metrics_repository.py
│       ├── models/                  # SQLAlchemy 2.0 ORM models
│       │   ├── base.py
│       │   ├── log_event.py
│       │   ├── service.py
│       │   ├── incident.py
│       │   ├── incident_analysis.py
│       │   ├── webhook_endpoint.py
│       │   └── webhook_delivery.py
│       ├── services/
│       │   ├── log_ingestion_service.py
│       │   ├── detection_service.py
│       │   ├── incident_service.py
│       │   ├── analysis_service.py
│       │   ├── webhook_service.py
│       │   └── health_metrics_service.py
│       ├── infrastructure/
│       │   ├── database.py          # async engine, session factory
│       │   ├── ai/
│       │   │   ├── client.py
│       │   │   └── prompts.py       # system/user prompt templates
│       │   └── webhooks/
│       │       └── dispatcher.py    # httpx async POST + simulation mode
│       ├── api/
│       │   └── v1/
│       │       ├── router.py        # aggregates v1 routes
│       │       ├── logs.py
│       │       ├── incidents.py
│       │       ├── webhooks.py
│       │       ├── metrics.py
│       │       └── services.py
│       └── workers/                 # Phase 2: background jobs
│           └── detection_worker.py
│   └── tests/
│       ├── unit/
│       ├── integration/
│       └── conftest.py
│
└── frontend/
    ├── Dockerfile
    ├── package.json
    ├── vite.config.ts
    ├── tailwind.config.js
    ├── tsconfig.json
    ├── index.html
    └── src/
        ├── main.tsx
        ├── App.tsx
        ├── api/                     # typed API client (fetch/axios)
        │   ├── client.ts
        │   └── types.ts             # generated or hand-maintained from OpenAPI
        ├── components/
        │   ├── layout/
        │   ├── charts/              # Recharts wrappers
        │   ├── incidents/
        │   └── logs/
        ├── hooks/
        │   ├── useIncidents.ts
        │   ├── useMetrics.ts
        │   └── useServices.ts
        ├── pages/
        │   ├── Dashboard.tsx
        │   ├── Incidents.tsx
        │   ├── IncidentDetail.tsx
        │   ├── Logs.tsx
        │   └── Settings.tsx
        ├── types/
        └── utils/
```

---

## 4. Database Schema

### 4.1 Entity-Relationship Diagram

```mermaid
erDiagram
    SERVICE ||--o{ LOG_EVENT : receives
    SERVICE ||--o{ INCIDENT : has
    INCIDENT ||--o| INCIDENT_ANALYSIS : has
    INCIDENT ||--o{ WEBHOOK_DELIVERY : triggers
    WEBHOOK_ENDPOINT ||--o{ WEBHOOK_DELIVERY : receives

    SERVICE {
        uuid id PK
        string name UK
        string environment
        jsonb metadata
        timestamptz created_at
        timestamptz updated_at
    }

    LOG_EVENT {
        uuid id PK
        uuid service_id FK
        timestamptz timestamp
        string level
        string message
        string trace_id
        jsonb attributes
        string source
        timestamptz ingested_at
    }

    INCIDENT {
        uuid id PK
        uuid service_id FK
        string title
        string severity
        string status
        string detection_type
        jsonb detection_context
        timestamptz detected_at
        timestamptz resolved_at
        timestamptz created_at
    }

    INCIDENT_ANALYSIS {
        uuid id PK
        uuid incident_id FK UK
        text summary
        text root_cause_hypothesis
        jsonb recommended_actions
        string model_used
        int tokens_used
        timestamptz generated_at
    }

    WEBHOOK_ENDPOINT {
        uuid id PK
        string name
        string url
        string secret
        boolean is_active
        jsonb event_filters
        timestamptz created_at
    }

    WEBHOOK_DELIVERY {
        uuid id PK
        uuid webhook_endpoint_id FK
        uuid incident_id FK
        string status
        int http_status
        jsonb payload
        jsonb response_body
        int attempt
        timestamptz delivered_at
    }

    METRIC_ROLLUP {
        uuid id PK
        uuid service_id FK
        timestamptz window_start
        int window_minutes
        int total_count
        int error_count
        int warn_count
        float error_rate
        timestamptz computed_at
    }
```

### 4.2 Table Definitions

#### `services`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | UUID | PK, default `gen_random_uuid()` | |
| `name` | VARCHAR(128) | NOT NULL, UNIQUE | e.g. `payment-api` |
| `environment` | VARCHAR(32) | NOT NULL, default `'production'` | `dev`, `staging`, `production` |
| `metadata` | JSONB | NOT NULL, default `{}` | team, owner, tags |
| `created_at` | TIMESTAMPTZ | NOT NULL | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | |

#### `log_events`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | UUID | PK | |
| `service_id` | UUID | FK → services, NOT NULL | |
| `timestamp` | TIMESTAMPTZ | NOT NULL | event time (client-provided) |
| `level` | VARCHAR(16) | NOT NULL | DEBUG, INFO, WARN, ERROR, FATAL |
| `message` | TEXT | NOT NULL | |
| `trace_id` | VARCHAR(64) | NULL | correlation |
| `attributes` | JSONB | NOT NULL, default `{}` | structured fields |
| `source` | VARCHAR(128) | NULL | host, pod, region |
| `ingested_at` | TIMESTAMPTZ | NOT NULL | server receipt time |

**Indexes:**
- `(service_id, timestamp DESC)` — primary query pattern
- `(service_id, level, timestamp DESC)` — error filtering
- `(trace_id)` WHERE `trace_id IS NOT NULL`
- `(ingested_at DESC)` — ingestion monitoring

**Partitioning (Phase 3):** Range partition by `timestamp` (daily/weekly).

#### `incidents`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | UUID | PK | |
| `service_id` | UUID | FK → services, NOT NULL | |
| `title` | VARCHAR(256) | NOT NULL | auto-generated from detection |
| `severity` | VARCHAR(16) | NOT NULL | `low`, `medium`, `high`, `critical` |
| `status` | VARCHAR(16) | NOT NULL | `open`, `investigating`, `resolved` |
| `detection_type` | VARCHAR(32) | NOT NULL | `error_spike`, `volume_anomaly`, `pattern_match` |
| `detection_context` | JSONB | NOT NULL | baseline, observed, window, threshold |
| `detected_at` | TIMESTAMPTZ | NOT NULL | |
| `resolved_at` | TIMESTAMPTZ | NULL | |
| `created_at` | TIMESTAMPTZ | NOT NULL | |

**Indexes:**
- `(service_id, status, detected_at DESC)`
- `(detected_at DESC)`

#### `incident_analyses`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | UUID | PK | |
| `incident_id` | UUID | FK → incidents, UNIQUE, NOT NULL | one analysis per incident (MVP) |
| `summary` | TEXT | NOT NULL | executive summary |
| `root_cause_hypothesis` | TEXT | NOT NULL | |
| `recommended_actions` | JSONB | NOT NULL | array of action strings |
| `model_used` | VARCHAR(64) | NOT NULL | |
| `tokens_used` | INTEGER | NULL | |
| `generated_at` | TIMESTAMPTZ | NOT NULL | |

#### `webhook_endpoints`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | UUID | PK | |
| `name` | VARCHAR(128) | NOT NULL | |
| `url` | TEXT | NOT NULL | target URL |
| `secret` | VARCHAR(256) | NULL | HMAC signing (Phase 2) |
| `is_active` | BOOLEAN | NOT NULL, default `true` | |
| `event_filters` | JSONB | NOT NULL, default `{}` | severity, service filters |
| `created_at` | TIMESTAMPTZ | NOT NULL | |

#### `webhook_deliveries`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | UUID | PK | |
| `webhook_endpoint_id` | UUID | FK → webhook_endpoints, NOT NULL | |
| `incident_id` | UUID | FK → incidents, NOT NULL | |
| `status` | VARCHAR(16) | NOT NULL | `pending`, `simulated`, `delivered`, `failed` |
| `http_status` | INTEGER | NULL | |
| `payload` | JSONB | NOT NULL | outbound body |
| `response_body` | JSONB | NULL | |
| `attempt` | INTEGER | NOT NULL, default `1` | |
| `delivered_at` | TIMESTAMPTZ | NULL | |

#### `metric_rollups`

Pre-aggregated windows for fast dashboard queries.

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | UUID | PK | |
| `service_id` | UUID | FK → services, NOT NULL | |
| `window_start` | TIMESTAMPTZ | NOT NULL | |
| `window_minutes` | INTEGER | NOT NULL | 1, 5, 15, 60 |
| `total_count` | INTEGER | NOT NULL | |
| `error_count` | INTEGER | NOT NULL | |
| `warn_count` | INTEGER | NOT NULL | |
| `error_rate` | FLOAT | NOT NULL | `error_count / total_count` |
| `computed_at` | TIMESTAMPTZ | NOT NULL | |

**Unique constraint:** `(service_id, window_start, window_minutes)`

---

## 5. Service Design

### 5.1 Service Catalog

| Service | Responsibility | Depends On |
|---|---|---|
| `LogIngestionService` | Validate, normalize, dedupe hints, persist logs, upsert service registry | `LogRepository`, `ServiceRepository` |
| `DetectionService` | Run detection algorithms on time windows; create/update incidents | `LogRepository`, `IncidentRepository`, `MetricsRepository` |
| `IncidentService` | CRUD incidents, state transitions, link related logs | `IncidentRepository`, `LogRepository` |
| `AnalysisService` | Build prompt context, invoke AI, persist analysis | `IncidentRepository`, `LogRepository`, `AIClient` |
| `WebhookService` | Match endpoints, build payloads, dispatch/simulate, record deliveries | `WebhookRepository`, `IncidentRepository`, `WebhookDispatcher` |
| `HealthMetricsService` | Compute/query rollups, trend series, service health scores | `MetricsRepository`, `LogRepository` |

### 5.2 Detection Algorithms (Domain)

#### Error Spike Detection

```
baseline = mean(error_rate) over trailing 60 minutes (excluding current window)
threshold = baseline + (multiplier × stddev)   # default multiplier = 3.0
trigger if current_5min_error_rate > max(threshold, absolute_floor)
           AND current_5min_error_count >= min_error_count   # default 5
```

#### Volume Anomaly Detection

```
expected = median(log_count) over same hour-of-day for past 7 days (MVP: trailing 24h median)
trigger if current_5min_count > expected × volume_multiplier   # default 2.5
           OR current_5min_count < expected × drop_multiplier  # default 0.2
```

#### Pattern Match (MVP-lite)

- Regex / keyword rules stored in service `metadata.detection_rules` (optional).
- Phase 2: dedicated `detection_rules` table.

### 5.3 Service Interaction (Incident Pipeline)

```mermaid
sequenceDiagram
    participant API
    participant LIS as LogIngestionService
    participant DS as DetectionService
    participant IS as IncidentService
    participant AS as AnalysisService
    participant WS as WebhookService
    participant AI as AIClient
    participant DB as PostgreSQL

    API->>LIS: ingest(batch)
    LIS->>DB: insert log_events
    LIS->>DS: evaluate(service_id)
    DS->>DB: aggregate window metrics
    alt anomaly detected
        DS->>IS: create_incident(context)
        IS->>DB: insert incident
        IS->>AS: analyze(incident_id)
        AS->>DB: fetch context logs
        AS->>AI: complete(prompt)
        AI-->>AS: analysis text
        AS->>DB: insert incident_analysis
        IS->>WS: notify(incident_id)
        WS->>DB: insert webhook_deliveries
    end
```

### 5.4 Repository Interfaces (Protocols)

```python
# Conceptual — not implemented yet

class LogRepository(Protocol):
    async def create_many(self, events: list[LogEventCreate]) -> list[LogEvent]: ...
    async def query(self, filters: LogQueryFilters) -> PaginatedResult[LogEvent]: ...
    async def aggregate_by_window(self, service_id, window_minutes, since, until) -> WindowMetrics: ...

class IncidentRepository(Protocol):
    async def create(self, incident: IncidentCreate) -> Incident: ...
    async def get_by_id(self, incident_id: UUID) -> Incident | None: ...
    async def list(self, filters: IncidentFilters) -> PaginatedResult[Incident]: ...
    async def update_status(self, incident_id, status) -> Incident: ...

class WebhookRepository(Protocol):
    async def list_active(self) -> list[WebhookEndpoint]: ...
    async def create_delivery(self, delivery: WebhookDeliveryCreate) -> WebhookDelivery: ...
```

### 5.5 Transaction Boundaries

| Operation | Transaction Scope |
|---|---|
| Log ingestion | Single transaction per batch insert |
| Incident creation + analysis + webhook | MVP: sequential with savepoints; Phase 2: saga/outbox pattern |
| Metrics rollup | Idempotent upsert per `(service_id, window_start, window_minutes)` |

### 5.6 Webhook Simulation Mode

When `WEBHOOK_SIMULATION_MODE=true` (default in dev):

- No outbound HTTP call is made.
- Delivery record is created with `status=simulated`.
- Payload is persisted for audit and UI inspection.
- Optional: POST to internal mock receiver container for integration tests.

---

## 6. API Design

**Base URL:** `/api/v1`  
**Format:** JSON  
**Auth (MVP):** Optional API key header `X-API-Key` (single tenant). Phase 2: JWT + RBAC.  
**Pagination:** Cursor-based (`?cursor=&limit=50`) for logs; offset acceptable for incidents in MVP.  
**Errors:** `{ "type", "title", "status", "detail", "request_id" }`

### 6.1 Endpoints

#### Health

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Liveness |
| GET | `/ready` | Readiness (DB ping) |

#### Services

| Method | Path | Description |
|---|---|---|
| GET | `/api/v1/services` | List registered services |
| GET | `/api/v1/services/{service_id}` | Get service detail + health summary |
| POST | `/api/v1/services` | Register service (optional; auto-created on ingest) |

#### Logs

| Method | Path | Description |
|---|---|---|
| POST | `/api/v1/logs` | Ingest single log event |
| POST | `/api/v1/logs/batch` | Ingest up to 500 events |
| GET | `/api/v1/logs` | Query logs (`service`, `level`, `from`, `to`, `trace_id`, `q`) |

**POST `/api/v1/logs` request:**

```json
{
  "service": "payment-api",
  "timestamp": "2026-06-17T10:30:00Z",
  "level": "ERROR",
  "message": "Connection timeout to upstream",
  "trace_id": "abc-123",
  "attributes": { "upstream": "stripe", "timeout_ms": 5000 },
  "source": "pod/payment-api-7f8b9"
}
```

#### Incidents

| Method | Path | Description |
|---|---|---|
| GET | `/api/v1/incidents` | List incidents (filters: `status`, `severity`, `service_id`) |
| GET | `/api/v1/incidents/{incident_id}` | Incident detail + analysis + related logs |
| PATCH | `/api/v1/incidents/{incident_id}` | Update status (`investigating`, `resolved`) |
| POST | `/api/v1/incidents/{incident_id}/analyze` | Re-trigger AI analysis |

#### Metrics

| Method | Path | Description |
|---|---|---|
| GET | `/api/v1/metrics/overview` | Platform-wide health snapshot |
| GET | `/api/v1/metrics/services/{service_id}/timeseries` | Error rate & volume series |
| GET | `/api/v1/metrics/services/{service_id}/health` | Current health score + open incidents |

**Query params for timeseries:** `from`, `to`, `granularity` (`1m`|`5m`|`15m`|`1h`)

#### Webhooks

| Method | Path | Description |
|---|---|---|
| GET | `/api/v1/webhooks/endpoints` | List endpoints |
| POST | `/api/v1/webhooks/endpoints` | Create endpoint |
| PATCH | `/api/v1/webhooks/endpoints/{id}` | Update / deactivate |
| GET | `/api/v1/webhooks/deliveries` | Delivery log (filter by incident, endpoint) |
| POST | `/api/v1/webhooks/test` | Send test payload to endpoint (simulated) |

### 6.2 OpenAPI

- Auto-generated at `/docs` (Swagger UI) and `/redoc`.
- Tags: `Health`, `Services`, `Logs`, `Incidents`, `Metrics`, `Webhooks`.
- Response models use Pydantic v2 with examples for each endpoint.
- Frontend TypeScript types generated via `openapi-typescript` in CI (Phase 2).

### 6.3 Rate Limiting (Phase 2)

| Endpoint | Limit |
|---|---|
| `POST /logs/batch` | 100 req/min per API key |
| `POST /logs` | 1000 req/min per API key |
| AI analysis | 10 req/min global |

---

## 7. Sequence Diagrams

### 7.1 Log Ingestion (Happy Path)

```mermaid
sequenceDiagram
    actor Agent as Log Agent
    participant API as FastAPI
    participant MW as Middleware
    participant LIS as LogIngestionService
    participant SR as ServiceRepository
    participant LR as LogRepository
    participant DS as DetectionService

    Agent->>API: POST /api/v1/logs/batch
    API->>MW: assign request_id
    MW->>LIS: ingest_batch(dto[])
    LIS->>LIS: validate + normalize levels
    LIS->>SR: upsert_service(name)
    SR-->>LIS: service_id
    LIS->>LR: create_many(events)
    LR-->>LIS: persisted[]
    LIS->>DS: evaluate_affected_services(ids)
    DS-->>LIS: detection_results[]
    LIS-->>API: IngestResponse(count, incidents_triggered)
    API-->>Agent: 202 Accepted
```

### 7.2 AI Incident Analysis

```mermaid
sequenceDiagram
    participant DS as DetectionService
    participant IS as IncidentService
    participant AS as AnalysisService
    participant LR as LogRepository
    participant AI as AIClient
    participant IR as IncidentRepository

    DS->>IS: create_incident(spike_context)
    IS->>IR: create(incident)
    IS->>AS: analyze(incident_id)
    AS->>IR: get_by_id(incident_id)
    AS->>LR: query(service, window, levels=[ERROR,WARN], limit=100)
    LR-->>AS: context_logs[]
    AS->>AS: build_prompt(incident, logs, metrics)
    AS->>AI: chat_completion(messages)
    alt AI success
        AI-->>AS: structured_response
        AS->>IR: save_analysis(incident_id, result)
    else AI failure
        AS->>IR: save_analysis(fallback_template)
    end
    AS-->>IS: IncidentAnalysis
```

### 7.3 Webhook Alert Dispatch

```mermaid
sequenceDiagram
    participant IS as IncidentService
    participant WS as WebhookService
    participant WR as WebhookRepository
    participant WD as WebhookDispatcher
    participant EXT as External Receiver

    IS->>WS: notify_incident(incident)
    WS->>WR: list_active_endpoints()
    WR-->>WS: endpoints[]
    loop each matching endpoint
        WS->>WS: build_payload(incident, analysis)
        alt simulation_mode
            WS->>WR: create_delivery(status=simulated)
        else live_mode
            WS->>WD: post(url, payload, headers)
            WD->>EXT: HTTP POST
            EXT-->>WD: 200 OK
            WD-->>WS: delivery_result
            WS->>WR: create_delivery(status=delivered)
        end
    end
```

### 7.4 Dashboard Health Trend Load

```mermaid
sequenceDiagram
    actor User
    participant FE as React Dashboard
    participant API as FastAPI
    participant HMS as HealthMetricsService
    participant MR as MetricsRepository

    User->>FE: open Dashboard
    FE->>API: GET /metrics/overview
    API->>HMS: get_overview()
    HMS->>MR: latest_rollups(all_services)
    MR-->>HMS: rollup[]
    HMS-->>API: OverviewResponse
    API-->>FE: JSON
    FE->>API: GET /metrics/services/{id}/timeseries?granularity=5m
    API->>HMS: get_timeseries(id, range)
    HMS->>MR: query_rollups(id, range, 5)
    MR-->>HMS: series[]
    HMS-->>API: TimeseriesResponse
    API-->>FE: JSON
    FE->>FE: render Recharts line/area charts
```

---

## 8. MVP Roadmap

### Phase 0 — Foundation (Week 1)

- [ ] Repository scaffolding: Docker Compose, PostgreSQL, FastAPI skeleton
- [ ] SQLAlchemy async engine, Alembic init, base models
- [ ] Structured logging, config, exception handlers, health endpoints
- [ ] React + Vite + Tailwind + Recharts scaffold

### Phase 1 — Log Ingestion (Week 1–2)

- [ ] `services`, `log_events` models + migrations
- [ ] `LogIngestionService` + repositories
- [ ] `POST /logs`, `POST /logs/batch`, `GET /logs`
- [ ] Auto service registration on ingest
- [ ] Basic log viewer page in frontend

### Phase 2 — Detection & Incidents (Week 2–3)

- [ ] Error spike + volume anomaly algorithms
- [ ] `incidents` model + `DetectionService`
- [ ] Synchronous detection trigger post-ingest (MVP)
- [ ] `GET /incidents`, `GET /incidents/{id}`, `PATCH` status
- [ ] Incidents list + detail UI

### Phase 3 — AI Analysis (Week 3)

- [ ] `AIClient` with OpenAI-compatible provider
- [ ] `AnalysisService` + prompt templates
- [ ] `incident_analyses` model
- [ ] Auto-analysis on incident creation; manual re-analyze endpoint
- [ ] Analysis panel in incident detail UI

### Phase 4 — Webhooks (Week 3–4)

- [ ] `webhook_endpoints`, `webhook_deliveries` models
- [ ] `WebhookService` with simulation mode
- [ ] CRUD endpoints + delivery log
- [ ] Settings page for webhook management

### Phase 5 — Metrics & Dashboard (Week 4)

- [ ] `metric_rollups` computation on ingest/detection cycle
- [ ] `HealthMetricsService` + metrics endpoints
- [ ] Dashboard: overview cards, error rate charts, incident timeline
- [ ] Service health badges

### Phase 6 — Hardening (Week 4–5)

- [ ] Unit tests for detection algorithms
- [ ] Integration tests for ingestion → incident pipeline
- [ ] OpenAPI examples and README
- [ ] `.env.example` with all variables documented
- [ ] Seed script for demo data

**MVP Definition of Done:**

- Ingest logs via API → detect error spike → create incident → generate AI analysis → simulate webhook → visualize on dashboard.
- All services run via `docker compose up`.
- OpenAPI docs complete and accurate.

---

## 9. Future Scalability Roadmap

### 9.1 Near-Term (Post-MVP, 1–3 months)

| Initiative | Benefit |
|---|---|
| **Redis + background workers** (ARQ/Celery) | Decouple detection/analysis from ingestion path; improve ingest latency |
| **Transactional outbox** | Reliable webhook delivery with at-least-once semantics |
| **SSE / WebSocket** live incident feed | Real-time dashboard without polling |
| **JWT auth + multi-tenancy** | `organizations`, `api_keys` tables; row-level isolation |
| **OpenAPI → TypeScript codegen** | Type-safe frontend client in CI |
| **Log retention policies** | Automated partition drop/archival to S3 |

### 9.2 Medium-Term (3–6 months)

| Initiative | Benefit |
|---|---|
| **TimescaleDB or partitioned PostgreSQL** | Efficient time-series at scale |
| **Streaming ingestion** (Kafka/NATS optional) | High-throughput log pipeline |
| **ML-based anomaly detection** | Seasonal decomposition, isolation forest on metrics |
| **Alert routing rules engine** | PagerDuty/Slack/Teams integrations |
| **SLO/SLI tracking** | Error budgets, burn rate alerts |
| **Distributed tracing correlation** | OpenTelemetry trace_id linking |

### 9.3 Long-Term (6–12 months)

| Initiative | Benefit |
|---|---|
| **Multi-region deployment** | Read replicas, regional ingest endpoints |
| **Horizontal API scaling** | Stateless API behind load balancer; connection pooling (PgBouncer) |
| **Dedicated metrics store** | VictoriaMetrics/Prometheus for sub-second queries |
| **LLM observability** | Track AI analysis quality, cost, latency; feedback loop |
| **Self-healing playbooks** | AI-suggested runbooks executed via automation hooks |
| **Plugin architecture** | Custom detection plugins, webhook transformers |

### 9.4 Scalability Targets

| Metric | MVP | Phase 2 | Phase 3 |
|---|---|---|---|
| Ingest throughput | 500 events/sec | 5,000 events/sec | 50,000 events/sec |
| Log retention | 7 days | 30 days | 90 days + archive |
| Detection latency | < 5s (sync) | < 2s (async) | < 500ms |
| Concurrent services | 50 | 500 | 5,000 |
| API availability target | best effort | 99.5% | 99.9% |

### 9.5 Observability of PulseOps Itself

- Export Prometheus metrics: ingest rate, detection latency, AI call duration, webhook success rate.
- Grafana dashboard template bundled in `/infra/monitoring`.
- Structured audit log for admin actions (Phase 2).

---

## 10. Environment Variables Reference

| Variable | Required | Default | Description |
|---|---|---|---|
| `DATABASE_URL` | Yes | — | `postgresql+asyncpg://...` |
| `LOG_LEVEL` | No | `INFO` | Logging verbosity |
| `CORS_ORIGINS` | No | `http://localhost:5173` | Comma-separated |
| `API_KEY` | No | — | Single-tenant API key (MVP) |
| `AI_ENABLED` | No | `true` | Disable AI for local dev |
| `AI_PROVIDER_BASE_URL` | If AI enabled | — | OpenAI-compatible base URL |
| `AI_PROVIDER_API_KEY` | If AI enabled | — | Provider API key |
| `AI_MODEL` | No | `gpt-4o-mini` | Model name |
| `WEBHOOK_SIMULATION_MODE` | No | `true` | Skip real HTTP in dev |
| `DETECTION_ERROR_MULTIPLIER` | No | `3.0` | Spike sensitivity |
| `DETECTION_MIN_ERROR_COUNT` | No | `5` | Minimum errors to trigger |

---

## 11. Glossary

| Term | Definition |
|---|---|
| **Incident** | A detected anomaly requiring attention, with lifecycle status |
| **Rollup** | Pre-aggregated metrics for a service time window |
| **Simulation mode** | Webhook delivery recorded without outbound HTTP |
| **Detection context** | JSON snapshot of baseline vs observed values at trigger time |
| **Service** | A logical application component identified by name |

---

*Document maintained as the source of truth for PulseOps AI implementation. Update this file when architectural decisions change.*
