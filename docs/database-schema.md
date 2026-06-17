# Production PostgreSQL Schema

**PulseOps AI · Database Design v2**  
**Migration:** `002_production_schema`  
**Tables:** `service_health`, `logs`, `alerts`, `incidents`, `webhook_events`

---

## Design Principles

| Principle | Implementation |
|---|---|
| UUID primary keys | `gen_random_uuid()` default via application layer |
| Timestamps | `TIMESTAMPTZ` on all temporal fields |
| Audit fields | `created_at`, `updated_at`, `created_by`, `updated_by` on every table |
| Soft delete | `deleted_at`, `deleted_by`, `is_deleted` on every table |
| Constraints | `CHECK` on enums, `RESTRICT`/`SET NULL` FK policies |
| Indexes | Composite, partial, and covering indexes for query patterns |

---

## Entity-Relationship Diagram

```mermaid
erDiagram
    SERVICE_HEALTH ||--o{ LOGS : receives
    SERVICE_HEALTH ||--o{ ALERTS : triggers
    SERVICE_HEALTH ||--o{ INCIDENTS : has
    SERVICE_HEALTH ||--o{ WEBHOOK_EVENTS : notifies

    ALERTS ||--o| INCIDENTS : escalates_to
    INCIDENTS ||--o| ALERTS : sourced_from

    ALERTS ||--o{ WEBHOOK_EVENTS : dispatches
    INCIDENTS ||--o{ WEBHOOK_EVENTS : dispatches

    SERVICE_HEALTH {
        uuid id PK
        varchar service_name UK
        varchar environment
        varchar health_status
        numeric health_score
        numeric error_rate
        int open_alerts_count
        int open_incidents_count
        bigint total_logs_24h
        timestamptz last_log_at
        timestamptz last_incident_at
        jsonb metadata
        timestamptz created_at
        timestamptz updated_at
        varchar created_by
        varchar updated_by
        timestamptz deleted_at
        varchar deleted_by
        boolean is_deleted
    }

    LOGS {
        uuid id PK
        uuid service_health_id FK
        timestamptz event_timestamp
        varchar level
        text message
        varchar trace_id
        varchar span_id
        jsonb attributes
        varchar source
        timestamptz ingested_at
        timestamptz created_at
        timestamptz updated_at
        varchar created_by
        varchar updated_by
        timestamptz deleted_at
        varchar deleted_by
        boolean is_deleted
    }

    ALERTS {
        uuid id PK
        uuid service_health_id FK
        uuid incident_id FK
        varchar alert_type
        varchar severity
        varchar status
        varchar title
        text description
        jsonb context
        timestamptz fired_at
        timestamptz resolved_at
        timestamptz acknowledged_at
        varchar acknowledged_by
        timestamptz created_at
        timestamptz updated_at
        varchar created_by
        varchar updated_by
        timestamptz deleted_at
        varchar deleted_by
        boolean is_deleted
    }

    INCIDENTS {
        uuid id PK
        uuid service_health_id FK
        uuid alert_id FK
        varchar title
        varchar severity
        varchar status
        varchar detection_type
        jsonb detection_context
        text analysis_summary
        text root_cause_hypothesis
        jsonb recommended_actions
        varchar ai_model
        int ai_tokens_used
        timestamptz detected_at
        timestamptz resolved_at
        timestamptz analyzed_at
        timestamptz created_at
        timestamptz updated_at
        varchar created_by
        varchar updated_by
        timestamptz deleted_at
        varchar deleted_by
        boolean is_deleted
    }

    WEBHOOK_EVENTS {
        uuid id PK
        uuid service_health_id FK
        uuid incident_id FK
        uuid alert_id FK
        varchar event_type
        varchar endpoint_name
        text endpoint_url
        varchar status
        int http_status
        jsonb payload
        jsonb response_body
        int attempt
        int max_attempts
        text error_message
        boolean simulation_mode
        timestamptz scheduled_at
        timestamptz delivered_at
        timestamptz created_at
        timestamptz updated_at
        varchar created_by
        varchar updated_by
        timestamptz deleted_at
        varchar deleted_by
        boolean is_deleted
    }
```

---

## Table Definitions

### `service_health`

Central service registry combining identity and live health metrics.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK | |
| `service_name` | VARCHAR(128) | NOT NULL, unique when active | Logical service identifier |
| `environment` | VARCHAR(32) | NOT NULL, default `production` | `dev`, `staging`, `production` |
| `health_status` | VARCHAR(16) | CHECK | `healthy`, `degraded`, `critical`, `unknown` |
| `health_score` | NUMERIC(5,2) | NOT NULL, default 100 | 0–100 composite score |
| `error_rate` | NUMERIC(8,6) | NOT NULL, default 0 | Rolling error rate |
| `open_alerts_count` | INTEGER | NOT NULL, default 0 | Denormalized counter |
| `open_incidents_count` | INTEGER | NOT NULL, default 0 | Denormalized counter |
| `total_logs_24h` | BIGINT | NOT NULL, default 0 | Rolling log volume |
| `last_log_at` | TIMESTAMPTZ | NULL | Last ingested log time |
| `last_incident_at` | TIMESTAMPTZ | NULL | Last incident time |
| `metadata` | JSONB | NOT NULL, default `{}` | Team, owner, tags |

**Indexes:**
- `uq_service_health_name_active` — UNIQUE (`service_name`) WHERE `deleted_at IS NULL`
- `ix_service_health_status`
- `ix_service_health_environment`
- `ix_service_health_last_log_at`

---

### `logs`

High-volume ingested log events. Designed for time-range queries and trace correlation.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK | |
| `service_health_id` | UUID | FK → service_health, RESTRICT | |
| `event_timestamp` | TIMESTAMPTZ | NOT NULL | Client-provided event time |
| `level` | VARCHAR(16) | CHECK | DEBUG, INFO, WARN, ERROR, FATAL |
| `message` | TEXT | NOT NULL | Log message body |
| `trace_id` | VARCHAR(64) | NULL | Distributed trace ID |
| `span_id` | VARCHAR(64) | NULL | Span within trace |
| `attributes` | JSONB | NOT NULL | Structured fields |
| `source` | VARCHAR(256) | NULL | Host, pod, region |
| `ingested_at` | TIMESTAMPTZ | NOT NULL | Server receipt time |

**Indexes:**
- `ix_logs_service_event_ts` — (`service_health_id`, `event_timestamp`)
- `ix_logs_service_level_event_ts` — (`service_health_id`, `level`, `event_timestamp`)
- `ix_logs_trace_id` — partial WHERE `trace_id IS NOT NULL`
- `ix_logs_active_service_ts` — partial WHERE `deleted_at IS NULL`
- `ix_logs_ingested_at`, `ix_logs_event_timestamp`

**Future:** Range partition by `event_timestamp` (daily).

---

### `alerts`

Detection signals fired before or during incident escalation.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK | |
| `service_health_id` | UUID | FK, RESTRICT | |
| `incident_id` | UUID | FK → incidents, SET NULL | Linked incident after escalation |
| `alert_type` | VARCHAR(32) | NOT NULL | `error_spike`, `volume_anomaly`, etc. |
| `severity` | VARCHAR(16) | CHECK | low, medium, high, critical |
| `status` | VARCHAR(16) | CHECK, default `firing` | firing, acknowledged, resolved, suppressed |
| `title` | VARCHAR(256) | NOT NULL | |
| `description` | TEXT | NULL | |
| `context` | JSONB | NOT NULL | Baseline vs observed snapshot |
| `fired_at` | TIMESTAMPTZ | NOT NULL | |
| `resolved_at` | TIMESTAMPTZ | NULL | |
| `acknowledged_at` | TIMESTAMPTZ | NULL | |
| `acknowledged_by` | VARCHAR(128) | NULL | |

**Indexes:**
- `ix_alerts_service_status_fired`
- `ix_alerts_open` — partial WHERE `status = 'firing' AND deleted_at IS NULL`

---

### `incidents`

Operational incidents with embedded AI analysis fields.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK | |
| `service_health_id` | UUID | FK, RESTRICT | |
| `alert_id` | UUID | FK → alerts, SET NULL | Source alert |
| `title` | VARCHAR(256) | NOT NULL | |
| `severity` | VARCHAR(16) | CHECK | |
| `status` | VARCHAR(16) | CHECK, default `open` | open, investigating, resolved |
| `detection_type` | VARCHAR(32) | NOT NULL | |
| `detection_context` | JSONB | NOT NULL | |
| `analysis_summary` | TEXT | NULL | AI-generated summary |
| `root_cause_hypothesis` | TEXT | NULL | AI root cause |
| `recommended_actions` | JSONB | NOT NULL | AI action list |
| `ai_model` | VARCHAR(64) | NULL | Model identifier |
| `ai_tokens_used` | INTEGER | NULL | Token consumption |
| `detected_at` | TIMESTAMPTZ | NOT NULL | |
| `resolved_at` | TIMESTAMPTZ | NULL | |
| `analyzed_at` | TIMESTAMPTZ | NULL | AI analysis timestamp |

**Indexes:**
- `ix_incidents_service_status_detected`
- `ix_incidents_open` — partial WHERE `status != 'resolved' AND deleted_at IS NULL`

---

### `webhook_events`

Outbound webhook delivery audit log with retry tracking.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK | |
| `service_health_id` | UUID | FK, SET NULL | |
| `incident_id` | UUID | FK, SET NULL | |
| `alert_id` | UUID | FK, SET NULL | |
| `event_type` | VARCHAR(64) | NOT NULL | `incident.created`, `alert.fired`, `test` |
| `endpoint_name` | VARCHAR(128) | NULL | |
| `endpoint_url` | TEXT | NOT NULL | |
| `status` | VARCHAR(16) | CHECK | pending, simulated, delivered, failed, cancelled |
| `http_status` | INTEGER | NULL | HTTP response code |
| `payload` | JSONB | NOT NULL | Outbound body |
| `response_body` | JSONB | NULL | Response snapshot |
| `attempt` | INTEGER | CHECK >= 1 | Current attempt |
| `max_attempts` | INTEGER | default 3 | Retry limit |
| `error_message` | TEXT | NULL | Last error |
| `simulation_mode` | BOOLEAN | default true | Skip real HTTP |
| `scheduled_at` | TIMESTAMPTZ | NULL | Retry schedule |
| `delivered_at` | TIMESTAMPTZ | NULL | Success timestamp |

**Constraints:**
- `ck_webhook_events_target` — at least one of `incident_id`, `alert_id`, or `event_type = 'test'`

**Indexes:**
- `ix_webhook_events_pending` — partial WHERE `status = 'pending' AND deleted_at IS NULL`

---

## Soft Delete Pattern

All tables include:

```sql
deleted_at  TIMESTAMPTZ NULL,
deleted_by  VARCHAR(128) NULL,
is_deleted  BOOLEAN NOT NULL DEFAULT false
```

Application queries should filter `WHERE is_deleted = false` (or `deleted_at IS NULL`). Partial unique indexes enforce uniqueness only on active rows.

**Restore:** Set `deleted_at = NULL`, `deleted_by = NULL`, `is_deleted = false`.

---

## Migration Path

| Revision | Description |
|---|---|
| `001` | Legacy v1 schema (services, log_events, etc.) |
| `002` | Drops v1 tables, creates production v2 schema |

```bash
cd backend && alembic upgrade head
```

---

## SQLAlchemy Models

| Table | Model | File |
|---|---|---|
| `service_health` | `ServiceHealth` | `app/models/service_health.py` |
| `logs` | `Log` | `app/models/log.py` |
| `alerts` | `Alert` | `app/models/alert.py` |
| `incidents` | `Incident` | `app/models/incident.py` |
| `webhook_events` | `WebhookEvent` | `app/models/webhook_event.py` |

Legacy aliases: `LogEvent = Log`, `Service = ServiceHealth`, `WebhookDelivery = WebhookEvent`
