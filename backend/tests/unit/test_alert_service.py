"""Unit tests for AlertService workflow."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.core.config import Settings
from app.schemas.ai import AIAnalyzeResponse
from app.schemas.anomaly import AnomalyDetectResponse, DetectorResultResponse
from app.schemas.alerts import AlertTestRequest
from app.services.alert_service import AlertService


@pytest.fixture
def settings():
    return Settings(anomaly_score_threshold=70.0, ai_auto_analyze=True)


@pytest.fixture
def mock_repos():
    alert_repo = AsyncMock()
    alert_repo.has_open_anomaly = AsyncMock(return_value=False)
    alert_repo.create = AsyncMock(side_effect=lambda alert: _with_id(alert))
    alert_repo.save = AsyncMock(side_effect=lambda alert: alert)

    incident_repo = AsyncMock()
    incident_repo.create = AsyncMock(side_effect=lambda incident: _with_id(incident))

    metrics_repo = AsyncMock()
    service = type("Svc", (), {"id": uuid4(), "service_name": "auth-service"})()
    metrics_repo.get_by_service_name = AsyncMock(return_value=service)

    return alert_repo, incident_repo, metrics_repo, service


def _with_id(obj):
    if getattr(obj, "id", None) is None:
        obj.id = uuid4()
    if getattr(obj, "created_at", None) is None:
        obj.created_at = datetime.now(UTC)
    return obj


@pytest.fixture
def alert_service(mock_repos, settings):
    alert_repo, incident_repo, metrics_repo, _service = mock_repos

    anomaly_service = AsyncMock()
    anomaly_service.detect_for_service = AsyncMock(
        return_value=AnomalyDetectResponse(
            anomaly=True,
            severity="HIGH",
            score=91.0,
            service="auth-service",
            detectors=[
                DetectorResultResponse(
                    detector="error_spike",
                    anomaly=True,
                    severity="HIGH",
                    score=91.0,
                    context={},
                )
            ],
        )
    )

    analysis_service = AsyncMock()
    analysis_service.analyze_and_persist = AsyncMock(
        return_value=AIAnalyzeResponse(
            summary="Error spike detected",
            root_cause="Upstream auth failure",
            severity="high",
            remediation=["Check token service"],
            model_used="fallback",
        )
    )

    webhook_service = AsyncMock()
    webhook_service.notify_alert = AsyncMock(return_value=[])

    service = AlertService(
        alert_repo,
        incident_repo,
        metrics_repo,
        anomaly_service,
        analysis_service,
        webhook_service,
        settings,
    )
    service._webhook_service = webhook_service
    service._analysis_service = analysis_service
    service._anomaly_service = anomaly_service
    return service


class TestAlertService:
    @pytest.mark.asyncio
    async def test_process_service_escalates_above_threshold(self, alert_service, mock_repos):
        alert_repo, incident_repo, _, _ = mock_repos

        result = await alert_service.process_service("auth-service")

        assert result is not None
        assert result.alert.title.startswith("Anomaly detected")
        assert result.incident.detection_type == "anomaly_composite"
        alert_repo.create.assert_awaited_once()
        incident_repo.create.assert_awaited_once()
        alert_service._webhook_service.notify_alert.assert_awaited_once()
        alert_service._analysis_service.analyze_and_persist.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_process_service_skips_below_threshold(self, alert_service):
        alert_service._anomaly_service.detect_for_service.return_value = AnomalyDetectResponse(
            anomaly=False,
            severity="LOW",
            score=10.0,
            service="auth-service",
            detectors=[],
        )

        result = await alert_service.process_service("auth-service")
        assert result is None

    @pytest.mark.asyncio
    async def test_test_workflow_force(self, alert_service):
        result = await alert_service.test_workflow(
            AlertTestRequest(service="auth-service", force=True)
        )
        assert result.alert.severity == "high"
        assert result.analysis.summary == "Error spike detected"
