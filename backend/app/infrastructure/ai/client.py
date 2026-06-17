"""OpenAI-compatible AI client."""

import json
import re
from dataclasses import dataclass
from typing import Any

import httpx

from app.core.config import Settings
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class AnalysisResult:
    summary: str
    root_cause_hypothesis: str
    recommended_actions: list[str]
    model_used: str
    severity: str = "medium"
    tokens_used: int | None = None


class AIClient:
    """Async HTTP client for OpenAI-compatible chat completion APIs."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._base_url = (settings.ai_provider_base_url or "").rstrip("/")
        self._api_key = settings.ai_provider_api_key
        self._model = settings.ai_model
        self._max_tokens = settings.ai_max_tokens
        self._timeout = settings.ai_timeout_seconds

    @property
    def is_configured(self) -> bool:
        return bool(self._settings.ai_enabled and self._base_url)

    async def complete(self, messages: list[dict[str, str]]) -> AnalysisResult:
        """Send chat completion request and parse structured analysis."""
        if not self.is_configured:
            return self._fallback_result("AI provider not configured")

        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"

        payload: dict[str, Any] = {
            "model": self._model,
            "messages": messages,
            "max_tokens": self._max_tokens,
            "temperature": 0.3,
        }

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(
                    f"{self._base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()

            content = data["choices"][0]["message"]["content"]
            tokens = data.get("usage", {}).get("total_tokens")
            parsed = self._parse_structured_response(content)
            parsed.model_used = self._model
            parsed.tokens_used = tokens
            return parsed
        except Exception as exc:
            logger.error("ai_completion_failed", error=str(exc))
            return self._fallback_result(f"AI analysis unavailable: {exc}")

    def _parse_structured_response(self, content: str) -> AnalysisResult:
        payload = self._extract_json_object(content)
        if payload:
            remediation = payload.get("remediation") or payload.get("recommended_actions") or []
            if isinstance(remediation, str):
                remediation = [remediation]
            return AnalysisResult(
                summary=str(payload.get("summary", content)),
                root_cause_hypothesis=str(
                    payload.get("root_cause")
                    or payload.get("root_cause_hypothesis")
                    or "See summary for details."
                ),
                recommended_actions=[str(action) for action in remediation],
                severity=str(payload.get("severity", "medium")).lower(),
                model_used=self._model,
            )
        return AnalysisResult(
            summary=content,
            root_cause_hypothesis="See summary for details.",
            recommended_actions=["Review incident context logs", "Check upstream dependencies"],
            severity="medium",
            model_used=self._model,
        )

    @staticmethod
    def _extract_json_object(content: str) -> dict[str, Any] | None:
        stripped = content.strip()
        fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", stripped, re.DOTALL)
        if fence_match:
            stripped = fence_match.group(1)
        try:
            data = json.loads(stripped)
            return data if isinstance(data, dict) else None
        except json.JSONDecodeError:
            object_match = re.search(r"\{.*\}", stripped, re.DOTALL)
            if not object_match:
                return None
            try:
                data = json.loads(object_match.group(0))
                return data if isinstance(data, dict) else None
            except json.JSONDecodeError:
                return None

    def _fallback_result(self, reason: str) -> AnalysisResult:
        return AnalysisResult(
            summary=f"Automated analysis unavailable. {reason}",
            root_cause_hypothesis="Manual investigation required.",
            recommended_actions=[
                "Review recent error logs for the affected service",
                "Check deployment and infrastructure changes",
            ],
            severity="medium",
            model_used="fallback",
            tokens_used=None,
        )
