"""Service health registry and metrics snapshot model."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, Index, Numeric, String, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database import Base
from app.models.base import AuditMixin, SoftDeleteMixin

if TYPE_CHECKING:
    from app.models.alert import Alert
    from app.models.incident import Incident
    from app.models.log import Log
    from app.models.webhook_event import WebhookEvent


class ServiceHealth(Base, AuditMixin, SoftDeleteMixin):
    """Registered service with current health metrics and counters."""

    __tablename__ = "service_health"
    __table_args__ = (
        Index(
            "uq_service_health_name_active",
            "service_name",
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
        Index("ix_service_health_status", "health_status"),
        Index("ix_service_health_environment", "environment"),
        Index("ix_service_health_last_log_at", "last_log_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    service_name: Mapped[str] = mapped_column(String(128), nullable=False)
    environment: Mapped[str] = mapped_column(String(32), nullable=False, default="production")
    health_status: Mapped[str] = mapped_column(String(16), nullable=False, default="healthy")
    health_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=100)
    error_rate: Mapped[Decimal] = mapped_column(Numeric(8, 6), nullable=False, default=0)
    open_alerts_count: Mapped[int] = mapped_column(nullable=False, default=0)
    open_incidents_count: Mapped[int] = mapped_column(nullable=False, default=0)
    total_logs_24h: Mapped[int] = mapped_column(nullable=False, default=0)
    last_log_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_incident_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )

    logs: Mapped[list["Log"]] = relationship(back_populates="service_health")
    alerts: Mapped[list["Alert"]] = relationship(back_populates="service_health")
    incidents: Mapped[list["Incident"]] = relationship(back_populates="service_health")
    webhook_events: Mapped[list["WebhookEvent"]] = relationship(back_populates="service_health")
