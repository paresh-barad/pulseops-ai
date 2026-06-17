"""Base model mixins — audit fields, soft delete, timestamps."""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database import Base
from app.utils.datetime import utc_now


class TimestampMixin:
    """Created/updated timestamps maintained by the application and database."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        server_default=func.now(),
        nullable=False,
    )


class AuditMixin(TimestampMixin):
    """Audit trail for record ownership and mutation tracking."""

    created_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    updated_by: Mapped[str | None] = mapped_column(String(128), nullable=True)


class SoftDeleteMixin:
    """Soft-delete support — rows are retained with deleted_at populated."""

    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    is_deleted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)

    def soft_delete(self, *, deleted_by: str | None = None) -> None:
        self.deleted_at = utc_now()
        self.deleted_by = deleted_by
        self.is_deleted = True

    def restore(self) -> None:
        self.deleted_at = None
        self.deleted_by = None
        self.is_deleted = False


__all__ = ["Base", "TimestampMixin", "AuditMixin", "SoftDeleteMixin"]
