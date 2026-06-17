"""Metrics engine service — aggregation, scoring, and cache orchestration."""

from datetime import timedelta
from uuid import UUID

from app.core.config import Settings
from app.core.exceptions import NotFoundError
from app.core.logging import get_logger
from app.domain.metrics import ComputedMetrics, compute_metrics
from app.domain.value_objects import ServiceAggregationRow, TrendBucketRow, WindowMetrics
from app.repositories.metrics_repository import NIL_SERVICE_ID
from app.infrastructure.cache.metrics_cache import MetricsCache
from app.repositories.metrics_repository import MetricsRepository
from app.schemas.metrics_engine import (
    MetricsSnapshotResponse,
    MetricsTrendPoint,
    MetricsTrendsResponse,
    PlatformMetricsResponse,
    ServiceMetricsResponse,
)
from app.utils.datetime import utc_now

logger = get_logger(__name__)

BASELINE_MULTIPLIER = 12  # 5min current vs 60min baseline


class MetricsService:
    def __init__(
        self,
        metrics_repo: MetricsRepository,
        cache: MetricsCache,
        settings: Settings,
    ) -> None:
        self._metrics_repo = metrics_repo
        self._cache = cache
        self._settings = settings
        self._cache_ttl = settings.metrics_cache_ttl_seconds

    async def get_metrics(
        self,
        *,
        service_name: str | None = None,
        window_minutes: int = 5,
    ) -> MetricsSnapshotResponse:
        cache_key = self._snapshot_cache_key(service_name, window_minutes)
        cached = await self._cache.get(cache_key)
        if cached:
            logger.debug("metrics_cache_hit", key=cache_key)
            return MetricsSnapshotResponse(**cached, cached=True)

        now = utc_now()
        since = now - timedelta(minutes=window_minutes)
        baseline_since = now - timedelta(minutes=window_minutes * BASELINE_MULTIPLIER)

        if service_name:
            service = await self._metrics_repo.get_by_service_name(service_name)
            if not service:
                raise NotFoundError(f"Service '{service_name}' not found")

            service_metrics = await self._compute_service_metrics(
                service_id=service.id,
                service_name=service.service_name,
                since=since,
                until=now,
                window_minutes=window_minutes,
                baseline_since=baseline_since,
            )
            platform = self._rollup_platform([service_metrics], window_minutes)
            response = MetricsSnapshotResponse(
                computed_at=now,
                window_minutes=window_minutes,
                cached=False,
                platform=platform,
                services=[service_metrics],
            )
        else:
            rows = await self._metrics_repo.aggregate_all_services(since=since, until=now)
            service_metrics_list = await self._compute_services_from_rows(
                rows=rows,
                since=since,
                until=now,
                window_minutes=window_minutes,
                baseline_since=baseline_since,
            )
            platform = self._rollup_platform(service_metrics_list, window_minutes)
            response = MetricsSnapshotResponse(
                computed_at=now,
                window_minutes=window_minutes,
                cached=False,
                platform=platform,
                services=service_metrics_list,
            )

        await self._cache.set(cache_key, response.model_dump(mode="json"), self._cache_ttl)
        logger.info(
            "metrics_computed",
            window_minutes=window_minutes,
            service=service_name,
            total_services=response.platform.total_services,
            logs_per_minute=response.platform.logs_per_minute,
        )
        return response

    async def get_trends(
        self,
        *,
        service_name: str | None = None,
        hours: int = 1,
        interval_minutes: int = 1,
    ) -> MetricsTrendsResponse:
        cache_key = self._trends_cache_key(service_name, hours, interval_minutes)
        cached = await self._cache.get(cache_key)
        if cached:
            return MetricsTrendsResponse(**cached, cached=True)

        now = utc_now()
        since = now - timedelta(hours=hours)
        service_id: UUID | None = None

        if service_name:
            service = await self._metrics_repo.get_by_service_name(service_name)
            if not service:
                raise NotFoundError(f"Service '{service_name}' not found")
            service_id = service.id

        buckets = await self._metrics_repo.aggregate_trend_buckets(
            service_health_id=service_id,
            since=since,
            until=now,
            interval_minutes=interval_minutes,
        )

        baseline_window = WindowMetrics(
            service_id=service_id or NIL_SERVICE_ID,
            window_start=since,
            window_minutes=max(hours * 60, 1),
            total_count=sum(bucket.total_count for bucket in buckets),
            error_count=sum(bucket.error_count for bucket in buckets),
            warn_count=sum(bucket.warn_count for bucket in buckets),
        )

        points: list[MetricsTrendPoint] = []
        for bucket in buckets:
            current = WindowMetrics(
                service_id=service_id or NIL_SERVICE_ID,
                window_start=bucket.bucket_start,
                window_minutes=interval_minutes,
                total_count=bucket.total_count,
                error_count=bucket.error_count,
                warn_count=bucket.warn_count,
            )
            computed = compute_metrics(current, baseline_window)
            points.append(self._to_trend_point(bucket, computed, interval_minutes))

        response = MetricsTrendsResponse(
            service=service_name,
            service_id=service_id,
            interval_minutes=interval_minutes,
            hours=hours,
            cached=False,
            points=points,
        )

        await self._cache.set(cache_key, response.model_dump(mode="json"), self._cache_ttl)
        logger.info(
            "metrics_trends_computed",
            service=service_name,
            hours=hours,
            interval_minutes=interval_minutes,
            points=len(points),
        )
        return response

    async def _compute_service_metrics(
        self,
        *,
        service_id: UUID,
        service_name: str,
        since,
        until,
        window_minutes: int,
        baseline_since,
    ) -> ServiceMetricsResponse:
        current = await self._metrics_repo.aggregate_window(
            service_health_id=service_id,
            since=since,
            until=until,
            window_minutes=window_minutes,
        )
        baseline = await self._metrics_repo.aggregate_window(
            service_health_id=service_id,
            since=baseline_since,
            until=since,
            window_minutes=window_minutes * BASELINE_MULTIPLIER,
        )
        computed = compute_metrics(current, baseline)
        return self._to_service_response(service_id, service_name, computed)

    async def _compute_services_from_rows(
        self,
        *,
        rows: list[ServiceAggregationRow],
        since,
        until,
        window_minutes: int,
        baseline_since,
    ) -> list[ServiceMetricsResponse]:
        results: list[ServiceMetricsResponse] = []
        for row in rows:
            current = WindowMetrics(
                service_id=row.service_health_id,
                window_start=since,
                window_minutes=window_minutes,
                total_count=row.total_count,
                error_count=row.error_count,
                warn_count=row.warn_count,
            )
            baseline = await self._metrics_repo.aggregate_window(
                service_health_id=row.service_health_id,
                since=baseline_since,
                until=since,
                window_minutes=window_minutes * BASELINE_MULTIPLIER,
            )
            computed = compute_metrics(current, baseline)
            results.append(
                self._to_service_response(row.service_health_id, row.service_name, computed)
            )
        return results

    @staticmethod
    def _to_service_response(
        service_id: UUID,
        service_name: str,
        computed: ComputedMetrics,
    ) -> ServiceMetricsResponse:
        return ServiceMetricsResponse(
            service_id=service_id,
            service_name=service_name,
            status=MetricsService._health_status(computed.error_percentage, computed.anomaly_score),
            logs_per_minute=computed.logs_per_minute,
            errors_per_minute=computed.errors_per_minute,
            warnings_per_minute=computed.warnings_per_minute,
            error_percentage=computed.error_percentage,
            health_score=computed.health_score,
            anomaly_score=computed.anomaly_score,
            total_logs=computed.total_logs,
            total_errors=computed.total_errors,
            total_warnings=computed.total_warnings,
        )

    @staticmethod
    def _to_trend_point(
        bucket: TrendBucketRow,
        computed: ComputedMetrics,
        interval_minutes: int,
    ) -> MetricsTrendPoint:
        return MetricsTrendPoint(
            timestamp=bucket.bucket_start,
            logs_per_minute=computed.logs_per_minute,
            errors_per_minute=computed.errors_per_minute,
            warnings_per_minute=computed.warnings_per_minute,
            error_percentage=computed.error_percentage,
            health_score=computed.health_score,
            anomaly_score=computed.anomaly_score,
            total_logs=computed.total_logs,
            total_errors=computed.total_errors,
            total_warnings=computed.total_warnings,
        )

    @staticmethod
    def _rollup_platform(
        services: list[ServiceMetricsResponse],
        window_minutes: int,
    ) -> PlatformMetricsResponse:
        total_logs = sum(service.total_logs for service in services)
        total_errors = sum(service.total_errors for service in services)
        total_warnings = sum(service.total_warnings for service in services)

        error_pct = round((total_errors / total_logs * 100), 4) if total_logs else 0.0
        avg_anomaly = (
            round(sum(service.anomaly_score for service in services) / len(services), 2)
            if services
            else 0.0
        )
        avg_health = (
            round(sum(service.health_score for service in services) / len(services), 2)
            if services
            else 100.0
        )

        return PlatformMetricsResponse(
            logs_per_minute=round(total_logs / window_minutes, 4),
            errors_per_minute=round(total_errors / window_minutes, 4),
            warnings_per_minute=round(total_warnings / window_minutes, 4),
            error_percentage=error_pct,
            health_score=avg_health,
            anomaly_score=avg_anomaly,
            total_logs=total_logs,
            total_errors=total_errors,
            total_warnings=total_warnings,
            total_services=len(services),
        )

    @staticmethod
    def _health_status(error_percentage: float, anomaly_score: float) -> str:
        if error_percentage >= 10 or anomaly_score >= 70:
            return "critical"
        if error_percentage >= 5 or anomaly_score >= 40:
            return "degraded"
        return "healthy"

    @staticmethod
    def _snapshot_cache_key(service_name: str | None, window_minutes: int) -> str:
        scope = service_name or "all"
        return f"metrics:v1:snapshot:{scope}:{window_minutes}"

    @staticmethod
    def _trends_cache_key(service_name: str | None, hours: int, interval_minutes: int) -> str:
        scope = service_name or "all"
        return f"metrics:v1:trends:{scope}:{hours}:{interval_minutes}"
