"""Webhook delivery event model."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database import Base
from app.models.base import AuditMixin, SoftDeleteMixin

if TYPE_CHECKING:
    from app.models.alert import Alert
    from app.models.incident import Incident
    from app.models.service_health import ServiceHealth

WEBHOOK_STATUSES = ("pending", "simulated", "delivered", "failed", "cancelled")


class WebhookEvent(Base, AuditMixin, SoftDeleteMixin):
    """Outbound webhook delivery attempt and audit record."""

    __tablename__ = "webhook_events"
    __table_args__ = (
        CheckConstraint(
            f"status IN {WEBHOOK_STATUSES}",
            name="ck_webhook_events_status",
        ),
        CheckConstraint(
            "incident_id IS NOT NULL OR alert_id IS NOT NULL OR event_type = 'test'",
            name="ck_webhook_events_target",
        ),
        CheckConstraint("attempt >= 1", name="ck_webhook_events_attempt"),
        Index("ix_webhook_events_incident_id", "incident_id"),
        Index("ix_webhook_events_alert_id", "alert_id"),
        Index("ix_webhook_events_status_delivered", "status", "delivered_at"),
        Index("ix_webhook_events_service_id", "service_health_id"),
        Index(
            "ix_webhook_events_pending",
            "scheduled_at",
            postgresql_where=text("status = 'pending' AND deleted_at IS NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    service_health_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("service_health.id", ondelete="SET NULL"),
        nullable=True,
    )
    incident_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("incidents.id", ondelete="SET NULL"),
        nullable=True,
    )
    alert_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("alerts.id", ondelete="SET NULL"),
        nullable=True,
    )
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    endpoint_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    endpoint_url: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    http_status: Mapped[int | None] = mapped_column(Integer, nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    response_body: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    attempt: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    simulation_mode: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    service_health: Mapped["ServiceHealth | None"] = relationship(back_populates="webhook_events")
    incident: Mapped["Incident | None"] = relationship(back_populates="webhook_events")
    alert: Mapped["Alert | None"] = relationship(back_populates="webhook_events")
