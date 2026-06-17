"""Log repository implementation."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import and_, func, select
from sqlalchemy.exc import SQLAlchemyError

from app.core.exceptions import AppException
from app.domain.enums import LogLevel
from app.domain.value_objects import LogPageResult, LogQueryFilters, WindowMetrics
from app.models.log import Log
from app.models.service_health import ServiceHealth
from app.repositories.base import BaseRepository
from app.schemas.logs import LogIngestRequest
from app.utils.datetime import utc_now


class LogRepositoryError(AppException):
    def __init__(self, message: str = "Failed to persist log event") -> None:
        super().__init__(message, status_code=500, error_type="database_error")


class LogRepository(BaseRepository):
    async def create_one(self, service_health_id: UUID, event: LogIngestRequest) -> Log:
        log = Log(
            service_health_id=service_health_id,
            event_timestamp=event.event_timestamp,
            level=event.level.value,
            message=event.message,
            trace_id=event.trace_id,
            attributes=event.metadata,
            source=event.source,
            ingested_at=utc_now(),
        )
        try:
            self._session.add(log)
            await self._session.flush()
            await self._session.refresh(log)
            return log
        except SQLAlchemyError as exc:
            await self._session.rollback()
            raise LogRepositoryError(f"Failed to insert log: {exc}") from exc

    async def create_many(
        self, service_health_id: UUID, events: list[LogIngestRequest]
    ) -> list[Log]:
        if not events:
            return []

        log_events = [
            Log(
                service_health_id=service_health_id,
                event_timestamp=event.event_timestamp,
                level=event.level.value,
                message=event.message,
                trace_id=event.trace_id,
                attributes=event.metadata,
                source=event.source,
                ingested_at=utc_now(),
            )
            for event in events
        ]
        try:
            self._session.add_all(log_events)
            await self._session.flush()
            for log in log_events:
                await self._session.refresh(log)
            return log_events
        except SQLAlchemyError as exc:
            await self._session.rollback()
            raise LogRepositoryError(f"Failed to insert log batch: {exc}") from exc

    async def fetch_page(self, filters: LogQueryFilters) -> LogPageResult:
        """Retrieve a page of logs with filters — optimized for indexed columns."""
        service_health_id = await self._resolve_service_health_id(filters.service_name)
        if filters.service_name and service_health_id is None:
            return LogPageResult(
                items=[],
                service_names={},
                total=0,
                page=filters.page,
                size=filters.size,
            )

        conditions = self._build_filter_conditions(filters, service_health_id)
        total = await self._count_logs(conditions)
        offset = (filters.page - 1) * filters.size

        order_clause = (
            Log.event_timestamp.asc()
            if filters.sort == "asc"
            else Log.event_timestamp.desc()
        )

        data_stmt = (
            select(Log)
            .where(*conditions)
            .order_by(order_clause)
            .offset(offset)
            .limit(filters.size)
        )
        result = await self._session.execute(data_stmt)
        items = list(result.scalars().all())

        service_names = await self._load_service_names(
            {log.service_health_id for log in items},
            preset_id=service_health_id,
            preset_name=filters.service_name,
        )

        return LogPageResult(
            items=items,
            service_names=service_names,
            total=total,
            page=filters.page,
            size=filters.size,
        )

    async def _resolve_service_health_id(self, service_name: str | None) -> UUID | None:
        if not service_name:
            return None

        result = await self._session.execute(
            select(ServiceHealth.id).where(
                ServiceHealth.service_name == service_name,
                ServiceHealth.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    @staticmethod
    def _build_filter_conditions(
        filters: LogQueryFilters,
        service_health_id: UUID | None,
    ) -> list:
        """Build WHERE clauses aligned with composite indexes on the logs table."""
        conditions = [Log.is_deleted.is_(False)]

        if service_health_id is not None:
            conditions.append(Log.service_health_id == service_health_id)
        if filters.level:
            conditions.append(Log.level == filters.level.upper())
        if filters.from_time:
            conditions.append(Log.event_timestamp >= filters.from_time)
        if filters.to_time:
            conditions.append(Log.event_timestamp <= filters.to_time)

        return conditions

    async def _count_logs(self, conditions: list) -> int:
        count_stmt = select(func.count()).select_from(Log).where(*conditions)
        result = await self._session.execute(count_stmt)
        return int(result.scalar_one())

    async def _load_service_names(
        self,
        service_ids: set[UUID],
        *,
        preset_id: UUID | None = None,
        preset_name: str | None = None,
    ) -> dict[UUID, str]:
        names: dict[UUID, str] = {}
        if preset_id and preset_name:
            names[preset_id] = preset_name

        missing = service_ids - set(names.keys())
        if not missing:
            return names

        result = await self._session.execute(
            select(ServiceHealth.id, ServiceHealth.service_name).where(
                ServiceHealth.id.in_(missing)
            )
        )
        for service_id, service_name in result.all():
            names[service_id] = service_name

        return names

    async def aggregate_window(
        self,
        service_health_id: UUID,
        window_minutes: int,
        since: datetime,
        until: datetime,
    ) -> WindowMetrics:
        error_levels = [LogLevel.ERROR.value, LogLevel.FATAL.value]
        warn_levels = [LogLevel.WARN.value]

        stmt = select(
            func.count().label("total"),
            func.count().filter(Log.level.in_(error_levels)).label("errors"),
            func.count().filter(Log.level.in_(warn_levels)).label("warns"),
        ).where(
            and_(
                Log.service_health_id == service_health_id,
                Log.event_timestamp >= since,
                Log.event_timestamp < until,
                Log.is_deleted.is_(False),
            )
        )

        result = await self._session.execute(stmt)
        row = result.one()

        return WindowMetrics(
            service_id=service_health_id,
            window_start=since,
            window_minutes=window_minutes,
            total_count=row.total or 0,
            error_count=row.errors or 0,
            warn_count=row.warns or 0,
        )
