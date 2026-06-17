"""Unit tests for AI client structured response parsing."""

import pytest

from app.core.config import Settings
from app.infrastructure.ai.client import AIClient


class TestAIClientParsing:
    def test_extract_json_object_from_fence(self):
        client = AIClient(Settings())
        payload = client._extract_json_object(
            '```json\n{"summary": "Spike", "root_cause": "DB", "severity": "high", "remediation": ["Restart"]}\n```'
        )
        assert payload is not None
        assert payload["summary"] == "Spike"

    def test_parse_structured_response(self):
        client = AIClient(Settings())
        content = (
            '{"summary": "Auth errors increased", "root_cause": "Token service down", '
            '"severity": "critical", "remediation": ["Failover tokens", "Scale replicas"]}'
        )
        result = client._parse_structured_response(content)
        assert result.summary == "Auth errors increased"
        assert result.root_cause_hypothesis == "Token service down"
        assert result.severity == "critical"
        assert len(result.recommended_actions) == 2

    @pytest.mark.asyncio
    async def test_fallback_when_not_configured(self):
        settings = Settings(ai_enabled=False, ai_provider_base_url=None)
        client = AIClient(settings)
        result = await client.complete([{"role": "user", "content": "test"}])
        assert result.model_used == "fallback"
        assert "unavailable" in result.summary.lower()
