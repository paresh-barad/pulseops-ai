"""Anomaly detection domain types and protocols."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class HistoricalLogBucket:
    """Single time bucket derived from historical logs."""

    timestamp: datetime
    total_count: int
    error_count: int
    warn_count: int = 0

    @property
    def error_rate(self) -> float:
        if self.total_count <= 0:
            return 0.0
        return self.error_count / self.total_count


@dataclass(frozen=True)
class LogTimeSeries:
    """Ordered historical log buckets (oldest → newest)."""

    buckets: tuple[HistoricalLogBucket, ...]
    service_name: str | None = None

    @property
    def latest(self) -> HistoricalLogBucket | None:
        return self.buckets[-1] if self.buckets else None

    def __len__(self) -> int:
        return len(self.buckets)


@dataclass(frozen=True)
class DetectorResult:
    """Output from a single detection algorithm."""

    detector: str
    anomaly: bool
    severity: str
    score: float
    context: dict = field(default_factory=dict)


@dataclass(frozen=True)
class AnomalyEvaluation:
    """Composite anomaly evaluation across detectors."""

    anomaly: bool
    severity: str
    score: float
    method: str
    detectors: tuple[DetectorResult, ...]
    context: dict = field(default_factory=dict)


@runtime_checkable
class AnomalyDetector(Protocol):
    """Pluggable anomaly detector interface."""

    name: str

    def detect(self, series: LogTimeSeries) -> DetectorResult: ...


def severity_from_score(score: float) -> str:
    """Map numeric score (0–100) to severity label."""
    if score >= 90:
        return "CRITICAL"
    if score >= 70:
        return "HIGH"
    if score >= 40:
        return "MEDIUM"
    return "LOW"


def normalize_severity(severity: str) -> str:
    return severity.upper()
