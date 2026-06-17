"""Z-score anomaly detection."""

from statistics import mean, pstdev

from app.domain.detection.base import (
    DetectorResult,
    HistoricalLogBucket,
    LogTimeSeries,
    severity_from_score,
)


class ZScoreDetector:
    """Detects statistical outliers using z-score on error counts."""

    name = "z_score"

    def __init__(
        self,
        *,
        z_threshold: float = 2.5,
        min_history: int = 5,
        min_error_count: int = 3,
        metric: str = "error_count",
    ) -> None:
        self._z_threshold = z_threshold
        self._min_history = min_history
        self._min_error_count = min_error_count
        self._metric = metric

    def detect(self, series: LogTimeSeries) -> DetectorResult:
        if len(series) < self._min_history + 1:
            return DetectorResult(
                detector=self.name,
                anomaly=False,
                severity="LOW",
                score=0.0,
                context={"reason": "insufficient_history", "required": self._min_history + 1},
            )

        history = series.buckets[:-1]
        current = series.latest
        assert current is not None

        values = [self._metric_value(bucket) for bucket in history]
        current_value = self._metric_value(current)
        avg = mean(values)
        stddev = pstdev(values) if len(values) > 1 else 0.0

        if stddev == 0:
            z_score = 0.0 if current_value == avg else (10.0 if current_value > avg else 0.0)
        else:
            z_score = (current_value - avg) / stddev

        triggered = abs(z_score) >= self._z_threshold and current_value >= self._min_error_count
        score = min(100.0, round(abs(z_score) * 20, 2))
        if not triggered:
            score = min(score, 39.0)

        return DetectorResult(
            detector=self.name,
            anomaly=triggered,
            severity=severity_from_score(score),
            score=score,
            context={
                "z_score": round(z_score, 4),
                "mean": round(avg, 4),
                "stddev": round(stddev, 4),
                "current_value": current_value,
                "z_threshold": self._z_threshold,
                "metric": self._metric,
            },
        )

    def _metric_value(self, bucket: HistoricalLogBucket) -> float:
        if self._metric == "error_rate":
            return bucket.error_rate
        if self._metric == "total_count":
            return float(bucket.total_count)
        return float(bucket.error_count)
