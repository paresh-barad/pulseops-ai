"""Pluggable AI enhancement for anomaly detection."""

from typing import Protocol, runtime_checkable

from app.domain.detection.base import AnomalyEvaluation, LogTimeSeries


@runtime_checkable
class AnomalyAIEngine(Protocol):
    """Replaceable AI engine that can refine anomaly scoring."""

    async def enhance(
        self,
        evaluation: AnomalyEvaluation,
        series: LogTimeSeries,
    ) -> AnomalyEvaluation: ...


class NoOpAnomalyAIEngine:
    """Default AI engine — returns evaluation unchanged."""

    async def enhance(
        self,
        evaluation: AnomalyEvaluation,
        series: LogTimeSeries,
    ) -> AnomalyEvaluation:
        return evaluation


class OpenAIAnomalyAIEngine:
    """OpenAI-compatible enhancer stub — delegates to rules until AI is configured."""

    def __init__(self, *, enabled: bool = False) -> None:
        self._enabled = enabled

    async def enhance(
        self,
        evaluation: AnomalyEvaluation,
        series: LogTimeSeries,
    ) -> AnomalyEvaluation:
        if not self._enabled or not evaluation.anomaly:
            return evaluation

        # Placeholder for future LLM-based severity refinement.
        # Keeps interface stable for swapping implementations.
        return evaluation
