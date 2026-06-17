"""Unit tests for z-score detector."""

from datetime import UTC, datetime, timedelta

from app.domain.detection.base import HistoricalLogBucket, LogTimeSeries
from app.domain.detection.z_score import ZScoreDetector


def _series(error_counts: list[int]) -> LogTimeSeries:
    start = datetime(2026, 6, 17, 10, 0, tzinfo=UTC)
    buckets = tuple(
        HistoricalLogBucket(
            timestamp=start + timedelta(minutes=index * 5),
            total_count=max(count * 10, count + 10),
            error_count=count,
        )
        for index, count in enumerate(error_counts)
    )
    return LogTimeSeries(buckets=buckets)


class TestZScoreDetector:
    def test_detects_outlier(self):
        detector = ZScoreDetector(z_threshold=2.0, min_history=4)
        result = detector.detect(_series([2, 3, 2, 3, 2, 40]))
        assert result.anomaly is True
        assert result.context["z_score"] > 2.0

    def test_no_anomaly_on_uniform_series(self):
        detector = ZScoreDetector(z_threshold=2.5, min_history=4)
        result = detector.detect(_series([5, 5, 5, 5, 5, 5]))
        assert result.anomaly is False
