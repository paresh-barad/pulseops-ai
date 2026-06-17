"""Metrics calculation domain logic."""

from dataclasses import dataclass

from app.domain.value_objects import WindowMetrics


@dataclass(frozen=True)
class ComputedMetrics:
    logs_per_minute: float
    errors_per_minute: float
    warnings_per_minute: float
    error_percentage: float
    health_score: float
    anomaly_score: float
    total_logs: int
    total_errors: int
    total_warnings: int


def per_minute_rate(count: int, window_minutes: int) -> float:
    if window_minutes <= 0:
        return 0.0
    return round(count / window_minutes, 4)


def compute_error_percentage(error_count: int, total_count: int) -> float:
    if total_count <= 0:
        return 0.0
    return round((error_count / total_count) * 100, 4)


def compute_anomaly_score(
    current: WindowMetrics,
    baseline: WindowMetrics,
) -> float:
    """Score 0–100 indicating deviation from baseline window."""
    if current.total_count == 0 and baseline.total_count == 0:
        return 0.0

    current_rate = current.error_rate
    baseline_rate = baseline.error_rate

    rate_delta = abs(current_rate - baseline_rate)
    rate_factor = rate_delta / max(baseline_rate, 0.001)

    baseline_per_min = baseline.total_count / max(baseline.window_minutes, 1)
    current_per_min = current.total_count / max(current.window_minutes, 1)
    volume_factor = current_per_min / max(baseline_per_min, 0.1)

    score = min(100.0, (rate_factor * 35) + (max(0.0, volume_factor - 1.0) * 25))
    if current.error_count >= 5 and current_rate > baseline_rate * 2:
        score = min(100.0, score + 20)

    return round(score, 2)


def compute_health_score(error_percentage: float, anomaly_score: float) -> float:
    """Composite health score 0–100 (higher is healthier)."""
    base = 100.0 - error_percentage
    anomaly_penalty = anomaly_score * 0.35
    return round(max(0.0, min(100.0, base - anomaly_penalty)), 2)


def compute_metrics(
    current: WindowMetrics,
    baseline: WindowMetrics,
) -> ComputedMetrics:
    error_pct = compute_error_percentage(current.error_count, current.total_count)
    anomaly = compute_anomaly_score(current, baseline)
    health = compute_health_score(error_pct, anomaly)

    return ComputedMetrics(
        logs_per_minute=per_minute_rate(current.total_count, current.window_minutes),
        errors_per_minute=per_minute_rate(current.error_count, current.window_minutes),
        warnings_per_minute=per_minute_rate(current.warn_count, current.window_minutes),
        error_percentage=error_pct,
        health_score=health,
        anomaly_score=anomaly,
        total_logs=current.total_count,
        total_errors=current.error_count,
        total_warnings=current.warn_count,
    )
