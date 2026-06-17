"""Error spike detection algorithm."""

from uuid import UUID

from app.domain.detection.base import (
    DetectorResult,
    LogTimeSeries,
    severity_from_score,
)
from app.domain.value_objects import DetectionResult, WindowMetrics
from app.repositories.metrics_repository import NIL_SERVICE_ID


def evaluate_error_spike(
    current: WindowMetrics,
    baseline_rate: float,
    baseline_stddev: float,
    *,
    multiplier: float = 3.0,
    min_error_count: int = 5,
    absolute_floor: float = 0.1,
) -> DetectionResult:
    """Detect error rate spikes against statistical baseline."""
    current_rate = current.error_rate
    threshold = baseline_rate + (multiplier * baseline_stddev)
    effective_threshold = max(threshold, absolute_floor)

    triggered = (
        current.error_count >= min_error_count
        and current_rate > effective_threshold
    )

    return DetectionResult(
        triggered=triggered,
        detection_type="error_spike",
        severity="high" if current_rate > effective_threshold * 2 else "medium",
        title=f"Error spike detected on service {current.service_id}",
        context={
            "baseline_rate": baseline_rate,
            "baseline_stddev": baseline_stddev,
            "threshold": effective_threshold,
            "observed_rate": current_rate,
            "observed_error_count": current.error_count,
            "window_minutes": current.window_minutes,
        },
    )


class ErrorSpikeDetector:
    """Error spike detector operating on historical log bucket series."""

    name = "error_spike"

    def __init__(
        self,
        *,
        multiplier: float = 3.0,
        min_error_count: int = 5,
        absolute_floor: float = 0.1,
        service_id: UUID | None = None,
    ) -> None:
        self._multiplier = multiplier
        self._min_error_count = min_error_count
        self._absolute_floor = absolute_floor
        self._service_id = service_id or NIL_SERVICE_ID

    def detect(self, series: LogTimeSeries) -> DetectorResult:
        if len(series) < 2:
            return DetectorResult(
                detector=self.name,
                anomaly=False,
                severity="LOW",
                score=0.0,
                context={"reason": "insufficient_history"},
            )

        current_bucket = series.latest
        assert current_bucket is not None
        baseline_buckets = series.buckets[:-1]

        baseline_total = sum(bucket.total_count for bucket in baseline_buckets)
        baseline_errors = sum(bucket.error_count for bucket in baseline_buckets)
        baseline_rate = baseline_errors / baseline_total if baseline_total else 0.0
        baseline_stddev = baseline_rate * 0.5

        current = WindowMetrics(
            service_id=self._service_id,
            window_start=current_bucket.timestamp,
            window_minutes=1,
            total_count=current_bucket.total_count,
            error_count=current_bucket.error_count,
            warn_count=current_bucket.warn_count,
        )

        legacy = evaluate_error_spike(
            current,
            baseline_rate,
            baseline_stddev,
            multiplier=self._multiplier,
            min_error_count=self._min_error_count,
            absolute_floor=self._absolute_floor,
        )

        if legacy.triggered:
            rate_ratio = current.error_rate / max(baseline_rate, 0.001)
            score = min(100.0, round(rate_ratio * 35 + current.error_count, 2))
        else:
            score = min(39.0, round(current.error_rate * 100, 2))

        return DetectorResult(
            detector=self.name,
            anomaly=legacy.triggered,
            severity=severity_from_score(score),
            score=score,
            context=legacy.context,
        )
