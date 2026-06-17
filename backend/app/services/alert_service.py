"""Alert workflow service — anomaly escalation pipeline."""

from dataclasses import dataclass
from typing import Any
from uuid import UUID

from app.core.config import Settings
from app.core.exceptions import NotFoundError, ValidationError as AppValidationError
from app.core.logging import get_logger
from app.models.alert import Alert
from app.models.incident import Incident
from app.repositories.alert_repository import AlertRepository
from app.repositories.incident_repository import IncidentRepository
from app.repositories.metrics_repository import MetricsRepository
from app.schemas.ai import AIAnalyzeResponse
from app.schemas.alerts import (
    AlertListResponse,
    AlertTestRequest,
    AlertWorkflowResponse,
    alert_to_response,
)
from app.schemas.anomaly import AnomalyDetectResponse
from app.schemas.incidents import incident_to_response
from app.schemas.webhooks import WebhookDeliveryResponse
from app.services.analysis_service import AnalysisService
from app.services.anomaly_service import AnomalyService
from app.services.webhook_service import WebhookService
from app.utils.datetime import utc_now

logger = get_logger(__name__)


@dataclass
class _EscalationInput:
    service_health_id: UUID
    service_name: str
    evaluation: AnomalyDetectResponse


class AlertService:
    """Orchestrates alert creation, webhooks, incidents, and AI analysis."""

    def __init__(
        self,
        alert_repo: AlertRepository,
        incident_repo: IncidentRepository,
        metrics_repo: MetricsRepository,
        anomaly_service: AnomalyService,
        analysis_service: AnalysisService,
        webhook_service: WebhookService,
        settings: Settings,
    ) -> None:
        self._alert_repo = alert_repo
        self._incident_repo = incident_repo
        self._metrics_repo = metrics_repo
        self._anomaly_service = anomaly_service
        self._analysis_service = analysis_service
        self._webhook_service = webhook_service
        self._settings = settings

    async def list_alerts(
        self,
        *,
        status: str | None = None,
        service_name: str | None = None,
        limit: int = 50,
        cursor: str | None = None,
    ) -> AlertListResponse:
        service_health_id = None
        if service_name:
            service = await self._metrics_repo.get_by_service_name(service_name)
            if not service:
                return AlertListResponse(items=[], next_cursor=None, has_more=False)
            service_health_id = service.id

        alerts, next_cursor, has_more = await self._alert_repo.list_alerts(
            status=status,
            service_health_id=service_health_id,
            limit=limit,
            cursor=cursor,
        )
        return AlertListResponse(
            items=[alert_to_response(alert) for alert in alerts],
            next_cursor=next_cursor,
            has_more=has_more,
        )

    async def process_service(self, service_name: str) -> AlertWorkflowResponse | None:
        """Run anomaly detection and escalate when score exceeds threshold."""
        if not self._settings.workflow_auto_trigger:
            return None

        try:
            evaluation = await self._anomaly_service.detect_for_service(service_name)
        except (NotFoundError, AppValidationError):
            return None

        if not self._should_escalate(evaluation):
            return None

        service = await self._metrics_repo.get_by_service_name(service_name)
        if not service:
            return None

        if await self._alert_repo.has_open_anomaly(service.id):
            logger.debug("alert_deduplicated", service=service_name)
            return None

        return await self._escalate(
            _EscalationInput(
                service_health_id=service.id,
                service_name=service_name,
                evaluation=evaluation,
            )
        )

    async def test_workflow(self, request: AlertTestRequest) -> AlertWorkflowResponse:
        """Exercise the full pipeline for a service (MVP test hook)."""
        service = await self._metrics_repo.get_by_service_name(request.service)
        if not service:
            raise NotFoundError(f"Service '{request.service}' not found")

        if request.force:
            evaluation = AnomalyDetectResponse(
                anomaly=True,
                severity="HIGH",
                score=max(self._settings.anomaly_score_threshold, 91.0),
                method="composite",
                service=request.service,
                detectors=[],
            )
        else:
            evaluation = await self._anomaly_service.detect_for_service(request.service)
            if not self._should_escalate(evaluation):
                raise AppValidationError(
                    "Anomaly score below threshold; use force=true to test pipeline",
                    details={
                        "score": evaluation.score,
                        "threshold": self._settings.anomaly_score_threshold,
                    },
                )

        endpoint = request.endpoint_url or self._settings.webhook_default_endpoint_url
        return await self._escalate(
            _EscalationInput(
                service_health_id=service.id,
                service_name=request.service,
                evaluation=evaluation,
            ),
            endpoint_url=endpoint,
            skip_dedup=request.force,
        )

    def _should_escalate(self, evaluation: AnomalyDetectResponse) -> bool:
        return evaluation.anomaly and evaluation.score >= self._settings.anomaly_score_threshold

    async def _escalate(
        self,
        payload: _EscalationInput,
        *,
        endpoint_url: str | None = None,
        skip_dedup: bool = False,
    ) -> AlertWorkflowResponse:
        if not skip_dedup and await self._alert_repo.has_open_anomaly(payload.service_health_id):
            raise AppValidationError(
                "Open anomaly alert already exists for service",
                details={"service": payload.service_name},
            )

        now = utc_now()
        severity = payload.evaluation.severity.lower()
        detection_context = self._build_detection_context(payload.evaluation)

        alert = Alert(
            service_health_id=payload.service_health_id,
            alert_type="anomaly_composite",
            severity=severity,
            status="firing",
            title=self._build_title(payload.service_name, payload.evaluation.score),
            description=f"Composite anomaly score {payload.evaluation.score}",
            context=detection_context,
            fired_at=now,
        )
        alert = await self._alert_repo.create(alert)

        webhook_url = endpoint_url or self._settings.webhook_default_endpoint_url
        webhook_events: list[WebhookDeliveryResponse] = []
        if webhook_url:
            webhook_events = await self._webhook_service.notify_alert(
                alert.id,
                endpoint_url=webhook_url,
            )

        incident = Incident(
            service_health_id=payload.service_health_id,
            alert_id=alert.id,
            title=alert.title,
            severity=severity,
            status="open",
            detection_type="anomaly_composite",
            detection_context=detection_context,
            detected_at=now,
        )
        incident = await self._incident_repo.create(incident)

        alert.incident_id = incident.id
        await self._alert_repo.save(alert)

        analysis = AIAnalyzeResponse(
            summary="Analysis pending",
            root_cause="Pending AI analysis",
            severity=severity,
            remediation=[],
            model_used="pending",
        )
        if self._settings.ai_auto_analyze:
            analysis = await self._analysis_service.analyze_and_persist(incident.id)

        logger.info(
            "alert_workflow_completed",
            service=payload.service_name,
            alert_id=str(alert.id),
            incident_id=str(incident.id),
            score=payload.evaluation.score,
        )

        return AlertWorkflowResponse(
            alert=alert_to_response(alert),
            incident=incident_to_response(incident),
            webhook_events=webhook_events,
            analysis=analysis,
        )

    @staticmethod
    def _build_title(service_name: str, score: float) -> str:
        return f"Anomaly detected on {service_name} (score {score:.0f})"

    @staticmethod
    def _build_detection_context(evaluation: AnomalyDetectResponse) -> dict[str, Any]:
        return {
            "anomaly": evaluation.anomaly,
            "score": evaluation.score,
            "severity": evaluation.severity,
            "method": evaluation.method,
            "service": evaluation.service,
            "detectors": [
                {
                    "detector": detector.detector,
                    "anomaly": detector.anomaly,
                    "severity": detector.severity,
                    "score": detector.score,
                    "context": detector.context,
                }
                for detector in evaluation.detectors
            ],
        }
