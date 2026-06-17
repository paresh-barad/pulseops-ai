"""Alert model — fired detection signals before/during incident lifecycle."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database import Base
from app.models.base import AuditMixin, SoftDeleteMixin

if TYPE_CHECKING:
    from app.models.incident import Incident
    from app.models.service_health import ServiceHealth
    from app.models.webhook_event import WebhookEvent

ALERT_STATUSES = ("firing", "acknowledged", "resolved", "suppressed")
ALERT_SEVERITIES = ("low", "medium", "high", "critical")


class Alert(Base, AuditMixin, SoftDeleteMixin):
    """Detection alert raised against a service."""

    __tablename__ = "alerts"
    __table_args__ = (
        CheckConstraint(
            f"status IN {ALERT_STATUSES}",
            name="ck_alerts_status",
        ),
        CheckConstraint(
            f"severity IN {ALERT_SEVERITIES}",
            name="ck_alerts_severity",
        ),
        Index("ix_alerts_service_status_fired", "service_health_id", "status", "fired_at"),
        Index("ix_alerts_fired_at", "fired_at"),
        Index("ix_alerts_incident_id", "incident_id"),
        Index(
            "ix_alerts_open",
            "service_health_id",
            "fired_at",
            postgresql_where=text("status = 'firing' AND deleted_at IS NULL"),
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
    incident_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("incidents.id", ondelete="SET NULL"),
        nullable=True,
    )
    alert_type: Mapped[str] = mapped_column(String(32), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="firing")
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    context: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    fired_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    acknowledged_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    acknowledged_by: Mapped[str | None] = mapped_column(String(128), nullable=True)

    service_health: Mapped["ServiceHealth"] = relationship(back_populates="alerts")
    incident: Mapped["Incident | None"] = relationship(
        foreign_keys=[incident_id],
    )
    webhook_events: Mapped[list["WebhookEvent"]] = relationship(back_populates="alert")
