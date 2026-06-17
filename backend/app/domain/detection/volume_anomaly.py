"""Volume anomaly detection algorithm."""

from app.domain.value_objects import DetectionResult, WindowMetrics


def evaluate_volume_anomaly(
    current: WindowMetrics,
    expected_count: float,
    *,
    volume_multiplier: float = 2.5,
    drop_multiplier: float = 0.2,
) -> DetectionResult:
    """Detect abnormal log volume (spike or drop)."""
    if expected_count <= 0:
        return DetectionResult(
            triggered=False,
            detection_type="volume_anomaly",
            severity="low",
            title="Insufficient baseline for volume detection",
            context={"expected_count": expected_count},
        )

    spike = current.total_count > expected_count * volume_multiplier
    drop = current.total_count < expected_count * drop_multiplier
    triggered = spike or drop

    severity = "medium"
    if spike and current.total_count > expected_count * (volume_multiplier * 2):
        severity = "high"
    if drop:
        severity = "high"

    direction = "spike" if spike else "drop" if drop else "normal"

    return DetectionResult(
        triggered=triggered,
        detection_type="volume_anomaly",
        severity=severity,
        title=f"Log volume {direction} detected on service {current.service_id}",
        context={
            "expected_count": expected_count,
            "observed_count": current.total_count,
            "volume_multiplier": volume_multiplier,
            "drop_multiplier": drop_multiplier,
            "direction": direction,
            "window_minutes": current.window_minutes,
        },
    )
