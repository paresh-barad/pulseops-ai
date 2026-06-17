"""Unit tests for MetricsService."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.core.config import Settings
from app.domain.value_objects import ServiceAggregationRow, TrendBucketRow, WindowMetrics
from app.infrastructure.cache.metrics_cache import InMemoryMetricsCache
from app.services.metrics_service import MetricsService


@pytest.fixture
def mock_metrics_repo():
    return AsyncMock(
        spec=[
            "aggregate_window",
            "aggregate_all_services",
            "aggregate_trend_buckets",
            "get_by_service_name",
        ]
    )


@pytest.fixture
def cache():
    return InMemoryMetricsCache()


@pytest.fixture
def metrics_service(mock_metrics_repo, cache):
    settings = Settings(metrics_cache_ttl_seconds=60)
    return MetricsService(mock_metrics_repo, cache, settings)


class TestMetricsService:
    @pytest.mark.asyncio
    async def test_get_metrics_all_services(self, metrics_service, mock_metrics_repo):
        service_id = uuid4()
        mock_metrics_repo.aggregate_all_services.return_value = [
            ServiceAggregationRow(
                service_health_id=service_id,
                service_name="auth-service",
                total_count=100,
                error_count=10,
                warn_count=5,
            )
        ]
        mock_metrics_repo.aggregate_window.return_value = WindowMetrics(
            service_id=service_id,
            window_start=datetime.now(UTC),
            window_minutes=60,
            total_count=500,
            error_count=5,
            warn_count=10,
        )

        result = await metrics_service.get_metrics(window_minutes=5)

        assert result.cached is False
        assert result.platform.total_services == 1
        assert result.platform.total_logs == 100
        assert result.services[0].service_name == "auth-service"
        assert result.services[0].logs_per_minute == 20.0

    @pytest.mark.asyncio
    async def test_get_metrics_uses_cache(self, metrics_service, mock_metrics_repo, cache):
        cached_payload = {
            "computed_at": datetime.now(UTC).isoformat(),
            "window_minutes": 5,
            "cached": False,
            "platform": {
                "logs_per_minute": 1.0,
                "errors_per_minute": 0.1,
                "warnings_per_minute": 0.2,
                "error_percentage": 10.0,
                "health_score": 90.0,
                "anomaly_score": 5.0,
                "total_logs": 5,
                "total_errors": 1,
                "total_warnings": 1,
                "total_services": 1,
            },
            "services": [],
        }
        await cache.set("metrics:v1:snapshot:all:5", cached_payload, 60)

        result = await metrics_service.get_metrics(window_minutes=5)

        assert result.cached is True
        mock_metrics_repo.aggregate_all_services.assert_not_called()

    @pytest.mark.asyncio
    async def test_get_trends_returns_points(self, metrics_service, mock_metrics_repo):
        bucket_time = datetime(2026, 6, 17, 10, 0, tzinfo=UTC)
        mock_metrics_repo.aggregate_trend_buckets.return_value = [
            TrendBucketRow(
                bucket_start=bucket_time,
                total_count=60,
                error_count=6,
                warn_count=3,
            )
        ]

        result = await metrics_service.get_trends(hours=1, interval_minutes=1)

        assert result.cached is False
        assert len(result.points) == 1
        assert result.points[0].total_logs == 60
        assert result.points[0].logs_per_minute == 60.0

    @pytest.mark.asyncio
    async def test_get_metrics_unknown_service_raises(self, metrics_service, mock_metrics_repo):
        mock_metrics_repo.get_by_service_name.return_value = None

        from app.core.exceptions import NotFoundError

        with pytest.raises(NotFoundError):
            await metrics_service.get_metrics(service_name="missing")
