"""Anomaly detection service."""

from datetime import timedelta
from uuid import UUID

from app.core.config import Settings
from app.core.exceptions import NotFoundError, ValidationError as AppValidationError
from app.core.logging import get_logger
from app.domain.detection import (
    AnomalyEngine,
    AnomalyEvaluation,
    ErrorSpikeDetector,
    HistoricalLogBucket,
    LogTimeSeries,
    MovingAverageDetector,
    ZScoreDetector,
)
from app.domain.value_objects import TrendBucketRow
from app.infrastructure.ai.anomaly_engine import AnomalyAIEngine, NoOpAnomalyAIEngine
from app.repositories.metrics_repository import MetricsRepository
from app.schemas.anomaly import AnomalyDetectRequest, AnomalyDetectResponse, DetectorResultResponse
from app.utils.datetime import utc_now

logger = get_logger(__name__)


class AnomalyService:
    """Orchestrates historical log analysis through modular detectors."""

    def __init__(
        self,
        engine: AnomalyEngine,
        metrics_repo: MetricsRepository,
        ai_engine: AnomalyAIEngine | None = None,
        settings: Settings | None = None,
    ) -> None:
        self._engine = engine
        self._metrics_repo = metrics_repo
        self._ai_engine = ai_engine or NoOpAnomalyAIEngine()
        self._settings = settings

    @classmethod
    def create_default(
        cls,
        metrics_repo: MetricsRepository,
        settings: Settings,
        ai_engine: AnomalyAIEngine | None = None,
    ) -> "AnomalyService":
        engine = AnomalyEngine(
            detectors=[
                MovingAverageDetector(window_size=5, threshold_multiplier=2.0),
                ZScoreDetector(z_threshold=2.5, min_history=5),
                ErrorSpikeDetector(
                    multiplier=settings.detection_error_multiplier,
                    min_error_count=settings.detection_min_error_count,
                ),
            ]
        )
        return cls(engine, metrics_repo, ai_engine=ai_engine, settings=settings)

    async def detect_from_request(self, request: AnomalyDetectRequest) -> AnomalyDetectResponse:
        buckets = tuple(bucket.to_domain() for bucket in request.buckets)
        series = LogTimeSeries(buckets=buckets, service_name=request.service)
        evaluation = await self._evaluate(series)
        return self._to_response(evaluation, service=request.service)

    async def detect_for_service(
        self,
        service_name: str,
        *,
        hours: int = 1,
        interval_minutes: int = 5,
    ) -> AnomalyDetectResponse:
        service = await self._metrics_repo.get_by_service_name(service_name)
        if not service:
            raise NotFoundError(f"Service '{service_name}' not found")

        now = utc_now()
        since = now - timedelta(hours=hours)
        trend_rows = await self._metrics_repo.aggregate_trend_buckets(
            service_health_id=service.id,
            since=since,
            until=now,
            interval_minutes=interval_minutes,
        )

        if len(trend_rows) < 2:
            raise AppValidationError(
                "Insufficient historical logs for anomaly detection",
                details={"minimum_buckets": 2, "found": len(trend_rows)},
            )

        buckets = tuple(self._row_to_bucket(row) for row in trend_rows)
        series = LogTimeSeries(buckets=buckets, service_name=service_name)
        evaluation = await self._evaluate(series)
        return self._to_response(evaluation, service=service_name)

    async def _evaluate(self, series: LogTimeSeries) -> AnomalyEvaluation:
        if len(series) < 2:
            raise AppValidationError(
                "At least two historical buckets are required",
                details={"received": len(series)},
            )

        evaluation = self._engine.evaluate(series)
        evaluation = await self._ai_engine.enhance(evaluation, series)

        logger.info(
            "anomaly_evaluated",
            service=series.service_name,
            anomaly=evaluation.anomaly,
            severity=evaluation.severity,
            score=evaluation.score,
            triggered=evaluation.context.get("triggered_detectors", []),
        )
        return evaluation

    @staticmethod
    def _row_to_bucket(row: TrendBucketRow) -> HistoricalLogBucket:
        return HistoricalLogBucket(
            timestamp=row.bucket_start,
            total_count=row.total_count,
            error_count=row.error_count,
            warn_count=row.warn_count,
        )

    @staticmethod
    def _to_response(
        evaluation: AnomalyEvaluation,
        *,
        service: str | None,
    ) -> AnomalyDetectResponse:
        return AnomalyDetectResponse(
            anomaly=evaluation.anomaly,
            severity=evaluation.severity,
            score=evaluation.score,
            method=evaluation.method,
            service=service,
            detectors=[
                DetectorResultResponse(
                    detector=result.detector,
                    anomaly=result.anomaly,
                    severity=result.severity,
                    score=result.score,
                    context=result.context,
                )
                for result in evaluation.detectors
            ],
        )
