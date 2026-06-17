"""Unit tests for AnalysisService."""

from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.core.config import Settings
from app.infrastructure.ai.client import AnalysisResult
from app.schemas.ai import AIAnalyzeRequest
from app.services.analysis_service import AnalysisService


@pytest.fixture
def mock_ai_provider():
    provider = AsyncMock()
    provider.complete = AsyncMock(
        return_value=AnalysisResult(
            summary="Service degraded",
            root_cause_hypothesis="Database connection pool exhausted",
            recommended_actions=["Increase pool size", "Restart workers"],
            severity="high",
            model_used="gpt-4o-mini",
            tokens_used=120,
        )
    )
    return provider


@pytest.fixture
def analysis_service(mock_ai_provider):
    incident_repo = AsyncMock()
    log_repo = AsyncMock()
    log_repo.fetch_page = AsyncMock(
        return_value=type(
            "R",
            (),
            {"items": [], "total": 0, "page": 1, "service_names": {}},
        )()
    )
    return AnalysisService(
        incident_repo,
        log_repo,
        Settings(),
        ai_provider=mock_ai_provider,
    )


class TestAnalysisService:
    @pytest.mark.asyncio
    async def test_analyze_request_ad_hoc(self, analysis_service):
        response = await analysis_service.analyze_request(
            AIAnalyzeRequest(
                service="payments-api",
                title="Payment failures",
                severity="high",
                detection_context={"score": 88},
            )
        )

        assert response.summary == "Service degraded"
        assert response.root_cause == "Database connection pool exhausted"
        assert response.severity == "high"
        assert len(response.remediation) == 2

    @pytest.mark.asyncio
    async def test_analyze_and_persist(self, analysis_service, mock_ai_provider):
        incident_id = uuid4()
        incident = type(
            "Incident",
            (),
            {
                "id": incident_id,
                "title": "Spike",
                "severity": "high",
                "detection_type": "anomaly_composite",
                "detection_context": {"score": 90},
                "service_health": type("SH", (), {"service_name": "auth-service"})(),
            },
        )()
        analysis_service._incident_repo.get_by_id = AsyncMock(return_value=incident)
        analysis_service._incident_repo.save_analysis = AsyncMock(return_value=incident)

        response = await analysis_service.analyze_and_persist(incident_id)

        assert response.incident_id == incident_id
        mock_ai_provider.complete.assert_awaited_once()
