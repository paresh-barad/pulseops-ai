"""AI provider abstraction — OpenAI-compatible implementations."""

from typing import Protocol, runtime_checkable

from app.infrastructure.ai.client import AIClient, AnalysisResult


@runtime_checkable
class AIProvider(Protocol):
    """Pluggable AI analysis provider."""

    @property
    def is_configured(self) -> bool: ...

    async def complete(self, messages: list[dict[str, str]]) -> AnalysisResult: ...


def create_ai_provider(settings) -> AIProvider:
    """Factory for the configured AI provider."""
    return AIClient(settings)
