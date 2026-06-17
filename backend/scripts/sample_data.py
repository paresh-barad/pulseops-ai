"""Sample log event generators for demo and seed data."""

from __future__ import annotations

import random
from datetime import UTC, datetime, timedelta
from typing import Any

DEMO_SERVICES = ("auth-service", "payments-api", "notifications")

NORMAL_MESSAGES: dict[str, list[str]] = {
    "auth-service": [
        "User login successful",
        "Token refreshed for session",
        "Password reset email queued",
        "OAuth callback handled",
        "Session validated",
    ],
    "payments-api": [
        "Payment intent created",
        "Charge captured successfully",
        "Refund request validated",
        "Webhook signature verified",
        "Ledger entry recorded",
    ],
    "notifications": [
        "Email notification dispatched",
        "Push token registered",
        "SMS delivery queued",
        "Template rendered",
        "Digest batch prepared",
    ],
}

WARN_MESSAGES: dict[str, list[str]] = {
    "auth-service": [
        "Slow token validation (>200ms)",
        "Elevated failed login attempts",
        "Cache miss on session lookup",
    ],
    "payments-api": [
        "Payment provider latency above SLO",
        "Retry scheduled for idempotent charge",
        "Unusual transaction volume detected",
    ],
    "notifications": [
        "SMTP connection slow to respond",
        "Queue depth above warning threshold",
        "Rate limit approaching for provider",
    ],
}

ERROR_MESSAGES: dict[str, list[str]] = {
    "auth-service": [
        "Database connection timeout on user lookup",
        "JWT signing key rotation failed",
        "Identity provider unreachable",
        "Session store read error",
        "Authentication service degraded",
    ],
    "payments-api": [
        "Payment gateway timeout",
        "Card processor returned 503",
        "Settlement batch failed",
        "Duplicate charge prevention triggered",
    ],
    "notifications": [
        "SMTP relay connection refused",
        "Push provider returned 500",
        "Template engine parse error",
    ],
}


def _pick(messages: dict[str, list[str]], service: str) -> str:
    return random.choice(messages[service])


def _event(
    *,
    service: str,
    level: str,
    message: str,
    timestamp: datetime,
    source: str = "backend",
) -> dict[str, Any]:
    return {
        "service": service,
        "level": level,
        "message": message,
        "source": source,
        "metadata": {"generator": "pulseops-seed"},
        "timestamp": timestamp.isoformat(),
    }


def generate_normal_logs(
    service: str,
    count: int,
    *,
    start: datetime,
    spread_minutes: int = 60,
) -> list[dict[str, Any]]:
    """Generate healthy INFO-level traffic."""
    events: list[dict[str, Any]] = []
    for index in range(count):
        offset = timedelta(minutes=random.randint(0, max(spread_minutes - 1, 0)))
        ts = start + offset + timedelta(seconds=random.randint(0, 59))
        events.append(
            _event(
                service=service,
                level="INFO",
                message=_pick(NORMAL_MESSAGES, service),
                timestamp=ts,
            )
        )
    return events


def generate_warning_logs(
    service: str,
    count: int,
    *,
    start: datetime,
    spread_minutes: int = 30,
) -> list[dict[str, Any]]:
    """Generate WARN-level events."""
    events: list[dict[str, Any]] = []
    for index in range(count):
        offset = timedelta(minutes=random.randint(0, max(spread_minutes - 1, 0)))
        ts = start + offset + timedelta(seconds=random.randint(0, 59))
        events.append(
            _event(
                service=service,
                level="WARN",
                message=_pick(WARN_MESSAGES, service),
                timestamp=ts,
            )
        )
    return events


def generate_error_spike_logs(
    service: str,
    count: int,
    *,
    anchor: datetime | None = None,
    window_minutes: int = 5,
) -> list[dict[str, Any]]:
    """Generate concentrated ERROR traffic to trigger anomaly detection."""
    anchor = anchor or datetime.now(UTC)
    events: list[dict[str, Any]] = []
    for index in range(count):
        ts = anchor - timedelta(minutes=window_minutes) + timedelta(seconds=index * 3)
        events.append(
            _event(
                service=service,
                level="ERROR",
                message=_pick(ERROR_MESSAGES, service),
                timestamp=ts,
                source="worker",
            )
        )
    return events


def build_demo_dataset(
    *,
    hours: int = 24,
    normal_per_service: int = 40,
    warnings_per_service: int = 8,
    spike_service: str = "auth-service",
    spike_errors: int = 35,
) -> list[dict[str, Any]]:
    """
    Build a full demo dataset:
    - Normal INFO logs spread across the lookback window
    - WARN logs for each service
    - ERROR spike on the target service in the most recent window
    """
    now = datetime.now(UTC)
    start = now - timedelta(hours=hours)
    events: list[dict[str, Any]] = []

    for service in DEMO_SERVICES:
        events.extend(
            generate_normal_logs(
                service,
                normal_per_service,
                start=start,
                spread_minutes=hours * 60,
            )
        )
        events.extend(
            generate_warning_logs(
                service,
                warnings_per_service,
                start=now - timedelta(hours=2),
                spread_minutes=120,
            )
        )

    events.extend(
        generate_error_spike_logs(
            spike_service,
            spike_errors,
            anchor=now,
            window_minutes=10,
        )
    )

    # A smaller spike on payments for chart variety
    events.extend(
        generate_error_spike_logs(
            "payments-api",
            12,
            anchor=now - timedelta(hours=1),
            window_minutes=5,
        )
    )

    events.sort(key=lambda item: item["timestamp"])
    return events
