"""Unit tests for anomaly engine and error spike detector."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from app.domain.detection import (
    AnomalyEngine,
    ErrorSpikeDetector,
    HistoricalLogBucket,
    LogTimeSeries,
    MovingAverageDetector,
    ZScoreDetector,
)
from app.domain.detection.error_spike import evaluate_error_spike
from app.domain.value_objects import WindowMetrics


def _metrics(total: int, errors: int) -> WindowMetrics:
    return WindowMetrics(
        service_id=uuid4(),
        window_start=datetime.now(UTC),
        window_minutes=5,
        total_count=total,
        error_count=errors,
        warn_count=0,
    )


def _series(error_counts: list[int]) -> LogTimeSeries:
    start = datetime(2026, 6, 17, 10, 0, tzinfo=UTC)
    buckets = tuple(
        HistoricalLogBucket(
            timestamp=start + timedelta(minutes=index * 5),
            total_count=100,
            error_count=count,
        )
        for index, count in enumerate(error_counts)
    )
    return LogTimeSeries(buckets=buckets)


class TestErrorSpikeLegacy:
    def test_not_triggered_below_threshold(self):
        current = _metrics(total=100, errors=2)
        result = evaluate_error_spike(
            current, baseline_rate=0.01, baseline_stddev=0.01, min_error_count=5
        )
        assert result.triggered is False

    def test_triggered_above_threshold(self):
        current = _metrics(total=100, errors=20)
        result = evaluate_error_spike(
            current, baseline_rate=0.01, baseline_stddev=0.01, min_error_count=5
        )
        assert result.triggered is True


class TestErrorSpikeDetector:
    def test_detects_spike_in_series(self):
        detector = ErrorSpikeDetector(min_error_count=5)
        result = detector.detect(_series([2, 2, 3, 2, 25]))
        assert result.anomaly is True
        assert result.detector == "error_spike"


class TestAnomalyEngine:
    def test_composite_aggregates_detectors(self):
        engine = AnomalyEngine(
            detectors=[
                MovingAverageDetector(window_size=3),
                ZScoreDetector(min_history=3),
                ErrorSpikeDetector(min_error_count=5),
            ]
        )
        result = engine.evaluate(_series([2, 2, 3, 2, 40]))

        assert result.anomaly is True
        assert result.severity in {"HIGH", "CRITICAL", "MEDIUM"}
        assert result.score > 0
        assert len(result.detectors) == 3

    def test_no_anomaly_on_stable_data(self):
        engine = AnomalyEngine(
            detectors=[
                MovingAverageDetector(window_size=3),
                ZScoreDetector(min_history=3),
                ErrorSpikeDetector(min_error_count=50),
            ]
        )
        result = engine.evaluate(_series([1, 1, 1, 1, 1, 1, 1]))
        assert result.anomaly is False
