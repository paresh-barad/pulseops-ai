"""Composite anomaly detection engine."""

from app.domain.detection.base import (
    AnomalyDetector,
    AnomalyEvaluation,
    DetectorResult,
    LogTimeSeries,
    normalize_severity,
    severity_from_score,
)


class AnomalyEngine:
    """Runs multiple detectors and aggregates results."""

    def __init__(self, detectors: list[AnomalyDetector]) -> None:
        self._detectors = detectors

    @property
    def detectors(self) -> list[AnomalyDetector]:
        return list(self._detectors)

    def evaluate(self, series: LogTimeSeries) -> AnomalyEvaluation:
        results = tuple(detector.detect(series) for detector in self._detectors)
        return self.aggregate(results)

    @staticmethod
    def aggregate(results: tuple[DetectorResult, ...]) -> AnomalyEvaluation:
        if not results:
            return AnomalyEvaluation(
                anomaly=False,
                severity="LOW",
                score=0.0,
                method="composite",
                detectors=(),
            )

        triggered = [result for result in results if result.anomaly]
        top = max(results, key=lambda result: result.score)

        anomaly = len(triggered) > 0
        score = top.score if anomaly else min(result.score for result in results)
        severity = normalize_severity(top.severity if anomaly else severity_from_score(score))

        return AnomalyEvaluation(
            anomaly=anomaly,
            severity=severity,
            score=round(score, 2),
            method="composite",
            detectors=results,
            context={
                "triggered_detectors": [result.detector for result in triggered],
                "top_detector": top.detector,
            },
        )
