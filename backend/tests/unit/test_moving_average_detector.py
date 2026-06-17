"""Unit tests for moving average detector."""

from datetime import UTC, datetime, timedelta

from app.domain.detection.base import HistoricalLogBucket, LogTimeSeries
from app.domain.detection.moving_average import MovingAverageDetector


def _series(error_counts: list[int]) -> LogTimeSeries:
    start = datetime(2026, 6, 17, 10, 0, tzinfo=UTC)
    buckets = tuple(
        HistoricalLogBucket(
            timestamp=start + timedelta(minutes=index * 5),
            total_count=max(count * 10, count),
            error_count=count,
        )
        for index, count in enumerate(error_counts)
    )
    return LogTimeSeries(buckets=buckets)


class TestMovingAverageDetector:
    def test_no_anomaly_on_stable_series(self):
        detector = MovingAverageDetector(window_size=3)
        result = detector.detect(_series([2, 2, 2, 2, 3]))
        assert result.anomaly is False

    def test_detects_spike(self):
        detector = MovingAverageDetector(window_size=3, threshold_multiplier=2.0)
        result = detector.detect(_series([2, 2, 3, 2, 30]))
        assert result.anomaly is True
        assert result.score > 40

    def test_insufficient_history(self):
        detector = MovingAverageDetector(window_size=5)
        result = detector.detect(_series([1, 2]))
        assert result.anomaly is False
        assert result.context["reason"] == "insufficient_history"
