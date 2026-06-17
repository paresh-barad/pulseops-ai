"""Detection algorithms package."""

from app.domain.detection.base import (
    AnomalyDetector,
    AnomalyEvaluation,
    DetectorResult,
    HistoricalLogBucket,
    LogTimeSeries,
    severity_from_score,
)
from app.domain.detection.engine import AnomalyEngine
from app.domain.detection.error_spike import ErrorSpikeDetector, evaluate_error_spike
from app.domain.detection.moving_average import MovingAverageDetector
from app.domain.detection.volume_anomaly import evaluate_volume_anomaly
from app.domain.detection.z_score import ZScoreDetector

__all__ = [
    "AnomalyDetector",
    "AnomalyEngine",
    "AnomalyEvaluation",
    "DetectorResult",
    "ErrorSpikeDetector",
    "HistoricalLogBucket",
    "LogTimeSeries",
    "MovingAverageDetector",
    "ZScoreDetector",
    "evaluate_error_spike",
    "evaluate_volume_anomaly",
    "severity_from_score",
]
