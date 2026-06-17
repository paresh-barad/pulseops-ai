"""Moving average anomaly detection."""

from statistics import mean

from app.domain.detection.base import (
    DetectorResult,
    HistoricalLogBucket,
    LogTimeSeries,
    severity_from_score,
)


class MovingAverageDetector:
    """Flags when the latest bucket deviates significantly from a moving average."""

    name = "moving_average"

    def __init__(
        self,
        *,
        window_size: int = 5,
        threshold_multiplier: float = 2.0,
        min_error_count: int = 3,
        metric: str = "error_count",
    ) -> None:
        self._window_size = window_size
        self._threshold_multiplier = threshold_multiplier
        self._min_error_count = min_error_count
        self._metric = metric

    def detect(self, series: LogTimeSeries) -> DetectorResult:
        if len(series) < self._window_size + 1:
            return DetectorResult(
                detector=self.name,
                anomaly=False,
                severity="LOW",
                score=0.0,
                context={"reason": "insufficient_history", "required": self._window_size + 1},
            )

        history = series.buckets[-(self._window_size + 1) : -1]
        current = series.latest
        assert current is not None

        historical_values = [self._metric_value(bucket) for bucket in history]
        moving_avg = mean(historical_values)
        current_value = self._metric_value(current)

        threshold = max(moving_avg * self._threshold_multiplier, self._min_error_count)
        triggered = current_value >= threshold and current_value >= self._min_error_count

        if moving_avg > 0:
            ratio = current_value / moving_avg
            score = min(100.0, round(ratio * 25, 2))
        else:
            score = min(100.0, float(current_value * 10))

        if not triggered:
            score = min(score, 39.0)

        return DetectorResult(
            detector=self.name,
            anomaly=triggered,
            severity=severity_from_score(score),
            score=score,
            context={
                "moving_average": round(moving_avg, 4),
                "current_value": current_value,
                "threshold": round(threshold, 4),
                "window_size": self._window_size,
                "metric": self._metric,
            },
        )

    def _metric_value(self, bucket: HistoricalLogBucket) -> float:
        if self._metric == "error_rate":
            return bucket.error_rate
        if self._metric == "total_count":
            return float(bucket.total_count)
        return float(bucket.error_count)
