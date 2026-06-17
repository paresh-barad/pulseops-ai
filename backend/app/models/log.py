"""Log ingestion model."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database import Base
from app.models.base import AuditMixin, SoftDeleteMixin
from app.utils.datetime import utc_now

if TYPE_CHECKING:
    from app.models.service_health import ServiceHealth

LOG_LEVELS = ("DEBUG", "INFO", "WARN", "ERROR", "FATAL")


class Log(Base, AuditMixin, SoftDeleteMixin):
    """Ingested structured log event."""

    __tablename__ = "logs"
    __table_args__ = (
        CheckConstraint(
            f"level IN {LOG_LEVELS}",
            name="ck_logs_level",
        ),
        Index("ix_logs_service_event_ts", "service_health_id", "event_timestamp"),
        Index("ix_logs_service_level_event_ts", "service_health_id", "level", "event_timestamp"),
        Index("ix_logs_trace_id", "trace_id", postgresql_where=text("trace_id IS NOT NULL")),
        Index("ix_logs_ingested_at", "ingested_at"),
        Index("ix_logs_event_timestamp", "event_timestamp"),
        Index(
            "ix_logs_active_service_ts",
            "service_health_id",
            "event_timestamp",
            postgresql_where=text("deleted_at IS NULL"),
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
    event_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    level: Mapped[str] = mapped_column(String(16), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    trace_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    span_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    attributes: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    source: Mapped[str | None] = mapped_column(String(256), nullable=True)
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    service_health: Mapped["ServiceHealth"] = relationship(back_populates="logs")
