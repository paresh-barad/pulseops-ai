"""Incident model — escalated operational events with AI analysis."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database import Base
from app.models.base import AuditMixin, SoftDeleteMixin
from app.utils.datetime import utc_now

if TYPE_CHECKING:
    from app.models.alert import Alert
    from app.models.service_health import ServiceHealth
    from app.models.webhook_event import WebhookEvent

INCIDENT_STATUSES = ("open", "investigating", "resolved")
INCIDENT_SEVERITIES = ("low", "medium", "high", "critical")


class Incident(Base, AuditMixin, SoftDeleteMixin):
    """Operational incident created from alerts or direct detection."""

    __tablename__ = "incidents"
    __table_args__ = (
        CheckConstraint(
            f"status IN {INCIDENT_STATUSES}",
            name="ck_incidents_status",
        ),
        CheckConstraint(
            f"severity IN {INCIDENT_SEVERITIES}",
            name="ck_incidents_severity",
        ),
        Index("ix_incidents_service_status_detected", "service_health_id", "status", "detected_at"),
        Index("ix_incidents_detected_at", "detected_at"),
        Index("ix_incidents_alert_id", "alert_id"),
        Index(
            "ix_incidents_open",
            "service_health_id",
            "detected_at",
            postgresql_where=text("status != 'resolved' AND deleted_at IS NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    service_health_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("service_health.id", ondelete="RESTRICT"),
        nullable=False,
    )
    alert_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("alerts.id", ondelete="SET NULL"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="open")
    detection_type: Mapped[str] = mapped_column(String(32), nullable=False)
    detection_context: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    analysis_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    root_cause_hypothesis: Mapped[str | None] = mapped_column(Text, nullable=True)
    recommended_actions: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    ai_model: Mapped[str | None] = mapped_column(String(64), nullable=True)
    ai_tokens_used: Mapped[int | None] = mapped_column(Integer, nullable=True)
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    analyzed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    service_health: Mapped["ServiceHealth"] = relationship(back_populates="incidents")
    linked_alert: Mapped["Alert | None"] = relationship(
        foreign_keys=[alert_id],
    )
    webhook_events: Mapped[list["WebhookEvent"]] = relationship(back_populates="incident")

    def mark_resolved(self, *, updated_by: str | None = None) -> None:
        self.status = "resolved"
        self.resolved_at = utc_now()
        self.updated_by = updated_by
