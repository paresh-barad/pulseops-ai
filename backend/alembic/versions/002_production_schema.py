"""Production PostgreSQL schema — replaces legacy v1 tables.

Revision ID: 002
Revises: 001
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Shared column helpers
UUID = postgresql.UUID(as_uuid=True)
JSONB = postgresql.JSONB(astext_type=sa.Text())


def _audit_columns() -> list[sa.Column]:
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("created_by", sa.String(length=128), nullable=True),
        sa.Column("updated_by", sa.String(length=128), nullable=True),
    ]


def _soft_delete_columns() -> list[sa.Column]:
    return [
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_by", sa.String(length=128), nullable=True),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    ]


def upgrade() -> None:
    # Drop legacy tables (v1 schema)
    op.drop_table("metric_rollups")
    op.drop_table("webhook_deliveries")
    op.drop_table("webhook_endpoints")
    op.drop_table("incident_analyses")
    op.drop_table("incidents")
    op.drop_table("log_events")
    op.drop_table("services")

    # --- service_health ---
    op.create_table(
        "service_health",
        sa.Column("id", UUID, nullable=False),
        sa.Column("service_name", sa.String(length=128), nullable=False),
        sa.Column("environment", sa.String(length=32), server_default="production", nullable=False),
        sa.Column("health_status", sa.String(length=16), server_default="healthy", nullable=False),
        sa.Column("health_score", sa.Numeric(5, 2), server_default="100.00", nullable=False),
        sa.Column("error_rate", sa.Numeric(8, 6), server_default="0", nullable=False),
        sa.Column("open_alerts_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("open_incidents_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("total_logs_24h", sa.BigInteger(), server_default="0", nullable=False),
        sa.Column("last_log_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_incident_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("metadata", JSONB, server_default=sa.text("'{}'::jsonb"), nullable=False),
        *_audit_columns(),
        *_soft_delete_columns(),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint(
            "health_status IN ('healthy', 'degraded', 'critical', 'unknown')",
            name="ck_service_health_status",
        ),
    )
    op.create_index("ix_service_health_status", "service_health", ["health_status"])
    op.create_index("ix_service_health_environment", "service_health", ["environment"])
    op.create_index("ix_service_health_last_log_at", "service_health", ["last_log_at"])
    op.create_index("ix_service_health_is_deleted", "service_health", ["is_deleted"])
    op.create_index(
        "uq_service_health_name_active",
        "service_health",
        ["service_name"],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )

    # --- logs ---
    op.create_table(
        "logs",
        sa.Column("id", UUID, nullable=False),
        sa.Column("service_health_id", UUID, nullable=False),
        sa.Column("event_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("level", sa.String(length=16), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("trace_id", sa.String(length=64), nullable=True),
        sa.Column("span_id", sa.String(length=64), nullable=True),
        sa.Column("attributes", JSONB, server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("source", sa.String(length=256), nullable=True),
        sa.Column("ingested_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        *_audit_columns(),
        *_soft_delete_columns(),
        sa.ForeignKeyConstraint(["service_health_id"], ["service_health.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint(
            "level IN ('DEBUG', 'INFO', 'WARN', 'ERROR', 'FATAL')",
            name="ck_logs_level",
        ),
    )
    op.create_index("ix_logs_service_event_ts", "logs", ["service_health_id", "event_timestamp"])
    op.create_index("ix_logs_service_level_event_ts", "logs", ["service_health_id", "level", "event_timestamp"])
    op.create_index("ix_logs_ingested_at", "logs", ["ingested_at"])
    op.create_index("ix_logs_event_timestamp", "logs", ["event_timestamp"])
    op.create_index("ix_logs_is_deleted", "logs", ["is_deleted"])
    op.create_index(
        "ix_logs_trace_id",
        "logs",
        ["trace_id"],
        postgresql_where=sa.text("trace_id IS NOT NULL"),
    )
    op.create_index(
        "ix_logs_active_service_ts",
        "logs",
        ["service_health_id", "event_timestamp"],
        postgresql_where=sa.text("deleted_at IS NULL"),
    )

    # --- alerts (incident_id added after incidents table) ---
    op.create_table(
        "alerts",
        sa.Column("id", UUID, nullable=False),
        sa.Column("service_health_id", UUID, nullable=False),
        sa.Column("alert_type", sa.String(length=32), nullable=False),
        sa.Column("severity", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="firing", nullable=False),
        sa.Column("title", sa.String(length=256), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("context", JSONB, server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("fired_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("acknowledged_by", sa.String(length=128), nullable=True),
        *_audit_columns(),
        *_soft_delete_columns(),
        sa.ForeignKeyConstraint(["service_health_id"], ["service_health.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint(
            "status IN ('firing', 'acknowledged', 'resolved', 'suppressed')",
            name="ck_alerts_status",
        ),
        sa.CheckConstraint(
            "severity IN ('low', 'medium', 'high', 'critical')",
            name="ck_alerts_severity",
        ),
    )
    op.create_index("ix_alerts_service_status_fired", "alerts", ["service_health_id", "status", "fired_at"])
    op.create_index("ix_alerts_fired_at", "alerts", ["fired_at"])
    op.create_index("ix_alerts_is_deleted", "alerts", ["is_deleted"])
    op.create_index(
        "ix_alerts_open",
        "alerts",
        ["service_health_id", "fired_at"],
        postgresql_where=sa.text("status = 'firing' AND deleted_at IS NULL"),
    )

    # --- incidents ---
    op.create_table(
        "incidents",
        sa.Column("id", UUID, nullable=False),
        sa.Column("service_health_id", UUID, nullable=False),
        sa.Column("alert_id", UUID, nullable=True),
        sa.Column("title", sa.String(length=256), nullable=False),
        sa.Column("severity", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="open", nullable=False),
        sa.Column("detection_type", sa.String(length=32), nullable=False),
        sa.Column("detection_context", JSONB, server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("analysis_summary", sa.Text(), nullable=True),
        sa.Column("root_cause_hypothesis", sa.Text(), nullable=True),
        sa.Column("recommended_actions", JSONB, server_default=sa.text("'[]'::jsonb"), nullable=False),
        sa.Column("ai_model", sa.String(length=64), nullable=True),
        sa.Column("ai_tokens_used", sa.Integer(), nullable=True),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("analyzed_at", sa.DateTime(timezone=True), nullable=True),
        *_audit_columns(),
        *_soft_delete_columns(),
        sa.ForeignKeyConstraint(["service_health_id"], ["service_health.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["alert_id"], ["alerts.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint(
            "status IN ('open', 'investigating', 'resolved')",
            name="ck_incidents_status",
        ),
        sa.CheckConstraint(
            "severity IN ('low', 'medium', 'high', 'critical')",
            name="ck_incidents_severity",
        ),
    )
    op.create_index("ix_incidents_service_status_detected", "incidents", ["service_health_id", "status", "detected_at"])
    op.create_index("ix_incidents_detected_at", "incidents", ["detected_at"])
    op.create_index("ix_incidents_alert_id", "incidents", ["alert_id"])
    op.create_index("ix_incidents_is_deleted", "incidents", ["is_deleted"])
    op.create_index(
        "ix_incidents_open",
        "incidents",
        ["service_health_id", "detected_at"],
        postgresql_where=sa.text("status != 'resolved' AND deleted_at IS NULL"),
    )

    # Link alerts → incidents (deferred circular FK)
    op.add_column("alerts", sa.Column("incident_id", UUID, nullable=True))
    op.create_foreign_key(
        "fk_alerts_incident_id",
        "alerts",
        "incidents",
        ["incident_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_alerts_incident_id", "alerts", ["incident_id"])

    # --- webhook_events ---
    op.create_table(
        "webhook_events",
        sa.Column("id", UUID, nullable=False),
        sa.Column("service_health_id", UUID, nullable=True),
        sa.Column("incident_id", UUID, nullable=True),
        sa.Column("alert_id", UUID, nullable=True),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("endpoint_name", sa.String(length=128), nullable=True),
        sa.Column("endpoint_url", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="pending", nullable=False),
        sa.Column("http_status", sa.Integer(), nullable=True),
        sa.Column("payload", JSONB, server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("response_body", JSONB, nullable=True),
        sa.Column("attempt", sa.Integer(), server_default="1", nullable=False),
        sa.Column("max_attempts", sa.Integer(), server_default="3", nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("simulation_mode", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        *_audit_columns(),
        *_soft_delete_columns(),
        sa.ForeignKeyConstraint(["service_health_id"], ["service_health.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["incident_id"], ["incidents.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["alert_id"], ["alerts.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint(
            "status IN ('pending', 'simulated', 'delivered', 'failed', 'cancelled')",
            name="ck_webhook_events_status",
        ),
        sa.CheckConstraint(
            "incident_id IS NOT NULL OR alert_id IS NOT NULL OR event_type = 'test'",
            name="ck_webhook_events_target",
        ),
        sa.CheckConstraint("attempt >= 1", name="ck_webhook_events_attempt"),
    )
    op.create_index("ix_webhook_events_incident_id", "webhook_events", ["incident_id"])
    op.create_index("ix_webhook_events_alert_id", "webhook_events", ["alert_id"])
    op.create_index("ix_webhook_events_status_delivered", "webhook_events", ["status", "delivered_at"])
    op.create_index("ix_webhook_events_service_id", "webhook_events", ["service_health_id"])
    op.create_index("ix_webhook_events_is_deleted", "webhook_events", ["is_deleted"])
    op.create_index(
        "ix_webhook_events_pending",
        "webhook_events",
        ["scheduled_at"],
        postgresql_where=sa.text("status = 'pending' AND deleted_at IS NULL"),
    )


def downgrade() -> None:
    op.drop_table("webhook_events")
    op.drop_constraint("fk_alerts_incident_id", "alerts", type_="foreignkey")
    op.drop_index("ix_alerts_incident_id", table_name="alerts")
    op.drop_column("alerts", "incident_id")
    op.drop_table("incidents")
    op.drop_table("alerts")
    op.drop_table("logs")
    op.drop_table("service_health")

    # Recreate v1 schema (abbreviated — run 001 downgrade separately if needed)
    # Downgrade to 001 is handled by: alembic downgrade 001
