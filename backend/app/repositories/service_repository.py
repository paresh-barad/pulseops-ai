"""Service health repository implementation."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import select

from app.domain.enums import LogLevel
from app.models.service_health import ServiceHealth
from app.repositories.base import BaseRepository
from app.utils.datetime import utc_now


class ServiceRepository(BaseRepository):
    async def get_by_name(self, name: str) -> ServiceHealth | None:
        result = await self._session.execute(
            select(ServiceHealth).where(
                ServiceHealth.service_name == name,
                ServiceHealth.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def get_by_id(self, service_id: UUID) -> ServiceHealth | None:
        result = await self._session.execute(
            select(ServiceHealth).where(
                ServiceHealth.id == service_id,
                ServiceHealth.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def upsert_by_name(self, name: str, environment: str = "production") -> ServiceHealth:
        existing = await self.get_by_name(name)
        if existing:
            return existing

        service = ServiceHealth(
            service_name=name,
            environment=environment,
            metadata_={},
        )
        self._session.add(service)
        await self._session.flush()
        return service

    async def record_log_activity(
        self,
        service_health_id: UUID,
        *,
        event_timestamp: datetime,
        level: str,
        log_count: int = 1,
    ) -> None:
        """Update service health counters after log ingestion."""
        service = await self.get_by_id(service_health_id)
        if not service:
            return

        service.last_log_at = event_timestamp
        service.total_logs_24h += log_count

        if level in {LogLevel.ERROR.value, LogLevel.FATAL.value}:
            service.health_status = "degraded"

        service.updated_at = utc_now()
        await self._session.flush()

    async def list_all(self) -> list[ServiceHealth]:
        result = await self._session.execute(
            select(ServiceHealth)
            .where(ServiceHealth.is_deleted.is_(False))
            .order_by(ServiceHealth.service_name)
        )
        return list(result.scalars().all())
