"""Metrics aggregation repository."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import and_, func, select

from app.domain.enums import LogLevel
from app.domain.value_objects import ServiceAggregationRow, TrendBucketRow, WindowMetrics

NIL_SERVICE_ID = UUID("00000000-0000-0000-0000-000000000000")
from app.models.log import Log
from app.models.service_health import ServiceHealth
from app.repositories.base import BaseRepository


class MetricsRepository(BaseRepository):
    """Efficient log aggregations for the metrics engine."""

    _ERROR_LEVELS = (LogLevel.ERROR.value, LogLevel.FATAL.value)
    _WARN_LEVELS = (LogLevel.WARN.value,)

    async def aggregate_window(
        self,
        *,
        service_health_id: UUID | None,
        since: datetime,
        until: datetime,
        window_minutes: int,
    ) -> WindowMetrics:
        conditions = [
            Log.is_deleted.is_(False),
            Log.event_timestamp >= since,
            Log.event_timestamp < until,
        ]
        if service_health_id is not None:
            conditions.append(Log.service_health_id == service_health_id)

        stmt = select(
            func.count().label("total"),
            func.count().filter(Log.level.in_(self._ERROR_LEVELS)).label("errors"),
            func.count().filter(Log.level.in_(self._WARN_LEVELS)).label("warns"),
        ).where(and_(*conditions))

        result = await self._session.execute(stmt)
        row = result.one()

        return WindowMetrics(
            service_id=service_health_id or NIL_SERVICE_ID,
            window_start=since,
            window_minutes=window_minutes,
            total_count=int(row.total or 0),
            error_count=int(row.errors or 0),
            warn_count=int(row.warns or 0),
        )

    async def aggregate_all_services(
        self,
        *,
        since: datetime,
        until: datetime,
    ) -> list[ServiceAggregationRow]:
        """Single grouped query — avoids N+1 per service."""
        stmt = (
            select(
                Log.service_health_id,
                ServiceHealth.service_name,
                func.count().label("total"),
                func.count().filter(Log.level.in_(self._ERROR_LEVELS)).label("errors"),
                func.count().filter(Log.level.in_(self._WARN_LEVELS)).label("warns"),
            )
            .join(ServiceHealth, Log.service_health_id == ServiceHealth.id)
            .where(
                Log.is_deleted.is_(False),
                Log.event_timestamp >= since,
                Log.event_timestamp < until,
                ServiceHealth.is_deleted.is_(False),
            )
            .group_by(Log.service_health_id, ServiceHealth.service_name)
            .order_by(ServiceHealth.service_name)
        )

        result = await self._session.execute(stmt)
        return [
            ServiceAggregationRow(
                service_health_id=row.service_health_id,
                service_name=row.service_name,
                total_count=int(row.total or 0),
                error_count=int(row.errors or 0),
                warn_count=int(row.warns or 0),
            )
            for row in result.all()
        ]

    async def aggregate_trend_buckets(
        self,
        *,
        service_health_id: UUID | None,
        since: datetime,
        until: datetime,
        interval_minutes: int,
    ) -> list[TrendBucketRow]:
        """Time-bucketed aggregation using date_trunc for efficient trends."""
        bucket = func.date_trunc("minute", Log.event_timestamp).label("bucket_start")

        conditions = [
            Log.is_deleted.is_(False),
            Log.event_timestamp >= since,
            Log.event_timestamp < until,
        ]
        if service_health_id is not None:
            conditions.append(Log.service_health_id == service_health_id)

        stmt = (
            select(
                bucket,
                func.count().label("total"),
                func.count().filter(Log.level.in_(self._ERROR_LEVELS)).label("errors"),
                func.count().filter(Log.level.in_(self._WARN_LEVELS)).label("warns"),
            )
            .where(and_(*conditions))
            .group_by(bucket)
            .order_by(bucket)
        )

        result = await self._session.execute(stmt)
        buckets = [
            TrendBucketRow(
                bucket_start=row.bucket_start,
                total_count=int(row.total or 0),
                error_count=int(row.errors or 0),
                warn_count=int(row.warns or 0),
            )
            for row in result.all()
        ]

        if interval_minutes <= 1:
            return buckets

        return self._merge_buckets(buckets, interval_minutes)

    @staticmethod
    def _merge_buckets(buckets: list[TrendBucketRow], interval_minutes: int) -> list[TrendBucketRow]:
        """Merge 1-minute SQL buckets into wider intervals."""
        if not buckets:
            return []

        merged: dict[datetime, TrendBucketRow] = {}
        for bucket in buckets:
            minute_offset = bucket.bucket_start.minute % interval_minutes
            aligned = bucket.bucket_start.replace(
                minute=bucket.bucket_start.minute - minute_offset,
                second=0,
                microsecond=0,
            )
            existing = merged.get(aligned)
            if existing:
                merged[aligned] = TrendBucketRow(
                    bucket_start=aligned,
                    total_count=existing.total_count + bucket.total_count,
                    error_count=existing.error_count + bucket.error_count,
                    warn_count=existing.warn_count + bucket.warn_count,
                )
            else:
                merged[aligned] = TrendBucketRow(
                    bucket_start=aligned,
                    total_count=bucket.total_count,
                    error_count=bucket.error_count,
                    warn_count=bucket.warn_count,
                )

        return sorted(merged.values(), key=lambda row: row.bucket_start)

    async def get_by_service_id(self, service_health_id: UUID) -> ServiceHealth | None:
        result = await self._session.execute(
            select(ServiceHealth).where(
                ServiceHealth.id == service_health_id,
                ServiceHealth.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def get_by_service_name(self, service_name: str) -> ServiceHealth | None:
        result = await self._session.execute(
            select(ServiceHealth).where(
                ServiceHealth.service_name == service_name,
                ServiceHealth.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def list_active_services(self) -> list[ServiceHealth]:
        result = await self._session.execute(
            select(ServiceHealth)
            .where(ServiceHealth.is_deleted.is_(False))
            .order_by(ServiceHealth.service_name)
        )
        return list(result.scalars().all())

    async def get_latest_for_services(self) -> list[ServiceHealth]:
        return await self.list_active_services()
