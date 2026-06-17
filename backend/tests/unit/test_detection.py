"""Detection algorithm unit tests."""

from datetime import UTC, datetime
from uuid import uuid4

from app.domain.detection.error_spike import evaluate_error_spike
from app.domain.detection.volume_anomaly import evaluate_volume_anomaly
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


def test_error_spike_not_triggered_below_threshold():
    current = _metrics(total=100, errors=2)
    result = evaluate_error_spike(current, baseline_rate=0.01, baseline_stddev=0.01, min_error_count=5)
    assert result.triggered is False


def test_error_spike_triggered_above_threshold():
    current = _metrics(total=100, errors=20)
    result = evaluate_error_spike(current, baseline_rate=0.01, baseline_stddev=0.01, min_error_count=5)
    assert result.triggered is True
    assert result.detection_type == "error_spike"


def test_volume_anomaly_spike():
    current = _metrics(total=500, errors=0)
    result = evaluate_volume_anomaly(current, expected_count=100, volume_multiplier=2.5)
    assert result.triggered is True
