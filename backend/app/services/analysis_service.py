"""AI incident analysis service."""

import json
from uuid import UUID

from app.core.config import Settings
from app.core.exceptions import NotFoundError, ValidationError as AppValidationError
from app.core.logging import get_logger
from app.domain.value_objects import LogQueryFilters
from app.infrastructure.ai.client import AIClient
from app.infrastructure.ai.prompts import build_analysis_messages
from app.infrastructure.ai.provider import AIProvider, create_ai_provider
from app.repositories.incident_repository import IncidentRepository
from app.repositories.log_repository import LogRepository
from app.schemas.ai import AIAnalyzeRequest, AIAnalyzeResponse
from app.schemas.incidents import IncidentAnalysisResponse
from app.utils.datetime import utc_now

logger = get_logger(__name__)


class AnalysisService:
    def __init__(
        self,
        incident_repo: IncidentRepository,
        log_repo: LogRepository,
        settings: Settings,
        ai_provider: AIProvider | None = None,
    ) -> None:
        self._incident_repo = incident_repo
        self._log_repo = log_repo
        self._settings = settings
        self._ai_provider = ai_provider or create_ai_provider(settings)

    async def analyze_incident(self, incident_id: UUID) -> IncidentAnalysisResponse:
        analysis = await self.analyze_and_persist(incident_id)
        return IncidentAnalysisResponse(
            id=incident_id,
            incident_id=incident_id,
            summary=analysis.summary,
            root_cause_hypothesis=analysis.root_cause,
            recommended_actions=analysis.remediation,
            model_used=analysis.model_used,
            tokens_used=analysis.tokens_used,
            generated_at=utc_now(),
        )

    async def analyze_and_persist(self, incident_id: UUID) -> AIAnalyzeResponse:
        incident = await self._incident_repo.get_by_id(incident_id)
        if not incident:
            raise NotFoundError(f"Incident {incident_id} not found")

        service_name = (
            incident.service_health.service_name if incident.service_health else "unknown"
        )
        analysis = await self._run_analysis(
            service_name=service_name,
            title=incident.title,
            severity=incident.severity,
            detection_type=incident.detection_type,
            detection_context=incident.detection_context,
        )

        incident.analysis_summary = analysis.summary
        incident.root_cause_hypothesis = analysis.root_cause
        incident.recommended_actions = analysis.remediation
        incident.severity = analysis.severity
        incident.ai_model = analysis.model_used
        incident.ai_tokens_used = analysis.tokens_used
        incident.analyzed_at = utc_now()
        await self._incident_repo.save_analysis(incident)

        logger.info("incident_analyzed", incident_id=str(incident_id), model=analysis.model_used)
        return analysis.model_copy(update={"incident_id": incident_id})

    async def analyze_request(self, request: AIAnalyzeRequest) -> AIAnalyzeResponse:
        if request.incident_id:
            return await self.analyze_and_persist(request.incident_id)

        if not request.service:
            raise AppValidationError("Either incident_id or service is required")

        return await self._run_analysis(
            service_name=request.service,
            title=request.title or f"Analysis for {request.service}",
            severity=request.severity or "medium",
            detection_type=request.detection_type,
            detection_context=request.detection_context,
        )

    async def _run_analysis(
        self,
        *,
        service_name: str,
        title: str,
        severity: str,
        detection_type: str,
        detection_context: dict,
    ) -> AIAnalyzeResponse:
        logs, _, _ = await self._fetch_logs_for_service(service_name)
        log_text = "\n".join(
            f"[{log.event_timestamp}] {log.level}: {log.message}" for log in logs[:50]
        )

        messages = build_analysis_messages(
            title=title,
            severity=severity,
            detection_type=detection_type,
            service_name=service_name,
            detection_context=json.dumps(detection_context, indent=2),
            log_events=log_text or "No logs available",
        )

        result = await self._ai_provider.complete(messages)
        return AIAnalyzeResponse(
            summary=result.summary,
            root_cause=result.root_cause_hypothesis,
            severity=result.severity,
            remediation=result.recommended_actions,
            model_used=result.model_used,
            tokens_used=result.tokens_used,
        )

    async def _fetch_logs_for_service(self, service_name: str):
        result = await self._log_repo.fetch_page(
            LogQueryFilters(service_name=service_name, page=1, size=100, sort="desc")
        )
        return result.items, result.total, result.page
