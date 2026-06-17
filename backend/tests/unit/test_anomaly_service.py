"""Unit tests for AnomalyService."""

from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock

import pytest

from app.core.config import Settings
from app.domain.detection import AnomalyEngine, ErrorSpikeDetector, MovingAverageDetector, ZScoreDetector
from app.domain.value_objects import TrendBucketRow
from app.infrastructure.ai.anomaly_engine import NoOpAnomalyAIEngine
from app.schemas.anomaly import AnomalyDetectRequest, HistoricalLogBucketInput
from app.services.anomaly_service import AnomalyService


def _engine() -> AnomalyEngine:
    return AnomalyEngine(
        detectors=[
            MovingAverageDetector(window_size=2),
            ZScoreDetector(min_history=2),
            ErrorSpikeDetector(min_error_count=3),
        ]
    )


@pytest.fixture
def mock_metrics_repo():
    repo = AsyncMock()
    repo.get_by_service_name = AsyncMock()
    repo.aggregate_trend_buckets = AsyncMock()
    return repo


@pytest.fixture
def anomaly_service(mock_metrics_repo):
    return AnomalyService(
        engine=_engine(),
        metrics_repo=mock_metrics_repo,
        ai_engine=NoOpAnomalyAIEngine(),
        settings=Settings(),
    )


class TestAnomalyService:
    @pytest.mark.asyncio
    async def test_detect_from_request_returns_response_shape(self, anomaly_service):
        request = AnomalyDetectRequest(
            service="auth-service",
            buckets=[
                HistoricalLogBucketInput(
                    timestamp=datetime(2026, 6, 17, 10, 0, tzinfo=UTC),
                    total_count=100,
                    error_count=2,
                ),
                HistoricalLogBucketInput(
                    timestamp=datetime(2026, 6, 17, 10, 5, tzinfo=UTC),
                    total_count=100,
                    error_count=40,
                ),
            ],
        )

        response = await anomaly_service.detect_from_request(request)

        assert response.anomaly is True
        assert response.severity in {"HIGH", "CRITICAL", "MEDIUM"}
        assert response.score > 0
        assert response.service == "auth-service"
        assert len(response.detectors) == 3

    @pytest.mark.asyncio
    async def test_detect_for_service_loads_trends(self, anomaly_service, mock_metrics_repo):
        service = type("Svc", (), {"id": "00000000-0000-0000-0000-000000000001"})()
        mock_metrics_repo.get_by_service_name.return_value = service
        mock_metrics_repo.aggregate_trend_buckets.return_value = [
            TrendBucketRow(datetime(2026, 6, 17, 10, 0, tzinfo=UTC), 100, 2, 1),
            TrendBucketRow(datetime(2026, 6, 17, 10, 5, tzinfo=UTC), 100, 35, 2),
        ]

        response = await anomaly_service.detect_for_service("auth-service")

        assert response.anomaly is True
        mock_metrics_repo.aggregate_trend_buckets.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_detect_for_unknown_service_raises(self, anomaly_service, mock_metrics_repo):
        mock_metrics_repo.get_by_service_name.return_value = None

        from app.core.exceptions import NotFoundError

        with pytest.raises(NotFoundError):
            await anomaly_service.detect_for_service("missing")
