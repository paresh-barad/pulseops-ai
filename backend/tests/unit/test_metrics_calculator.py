"""Unit tests for metrics calculator."""

from datetime import UTC, datetime
from uuid import uuid4

from app.domain.metrics.calculator import (
    compute_anomaly_score,
    compute_error_percentage,
    compute_health_score,
    compute_metrics,
    per_minute_rate,
)
from app.domain.value_objects import WindowMetrics


def _window(total: int, errors: int, warns: int = 0, minutes: int = 5) -> WindowMetrics:
    return WindowMetrics(
        service_id=uuid4(),
        window_start=datetime.now(UTC),
        window_minutes=minutes,
        total_count=total,
        error_count=errors,
        warn_count=warns,
    )


class TestPerMinuteRate:
    def test_calculates_rate(self):
        assert per_minute_rate(50, 5) == 10.0

    def test_zero_window_returns_zero(self):
        assert per_minute_rate(50, 0) == 0.0


class TestErrorPercentage:
    def test_calculates_percentage(self):
        assert compute_error_percentage(5, 100) == 5.0

    def test_zero_total_returns_zero(self):
        assert compute_error_percentage(0, 0) == 0.0


class TestAnomalyScore:
    def test_no_data_returns_zero(self):
        current = _window(0, 0)
        baseline = _window(0, 0)
        assert compute_anomaly_score(current, baseline) == 0.0

    def test_spike_increases_score(self):
        current = _window(100, 20)
        baseline = _window(600, 10, minutes=60)
        score = compute_anomaly_score(current, baseline)
        assert score > 0


class TestComputeMetrics:
    def test_returns_all_fields(self):
        current = _window(100, 10, 5)
        baseline = _window(500, 5, 10, minutes=60)
        result = compute_metrics(current, baseline)

        assert result.logs_per_minute == 20.0
        assert result.errors_per_minute == 2.0
        assert result.warnings_per_minute == 1.0
        assert result.error_percentage == 10.0
        assert 0 <= result.health_score <= 100
        assert 0 <= result.anomaly_score <= 100


class TestHealthScore:
    def test_high_error_lowers_score(self):
        assert compute_health_score(50.0, 0.0) < compute_health_score(5.0, 0.0)

    def test_anomaly_penalty(self):
        assert compute_health_score(5.0, 50.0) < compute_health_score(5.0, 0.0)
