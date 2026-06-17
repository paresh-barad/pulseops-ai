"""Incident management service."""

from uuid import UUID

from app.core.exceptions import NotFoundError
from app.domain.value_objects import LogQueryFilters
from app.repositories.incident_repository import IncidentRepository
from app.repositories.log_repository import LogRepository
from app.schemas.incidents import (
    IncidentAnalysisResponse,
    IncidentDetailResponse,
    IncidentListResponse,
    IncidentResponse,
    incident_to_response,
)
from app.schemas.logs import LogEventResponse


class IncidentService:
    def __init__(
        self,
        incident_repo: IncidentRepository,
        log_repo: LogRepository,
    ) -> None:
        self._incident_repo = incident_repo
        self._log_repo = log_repo

    async def list_incidents(
        self,
        *,
        status: str | None = None,
        severity: str | None = None,
        service_id: UUID | None = None,
        limit: int = 50,
        cursor: str | None = None,
    ) -> IncidentListResponse:
        items, next_cursor, has_more = await self._incident_repo.list(
            status=status,
            severity=severity,
            service_id=service_id,
            limit=limit,
            cursor=cursor,
        )
        return IncidentListResponse(
            items=[incident_to_response(i) for i in items],
            next_cursor=next_cursor,
            has_more=has_more,
        )

    async def get_incident(self, incident_id: UUID) -> IncidentDetailResponse:
        incident = await self._incident_repo.get_by_id(incident_id)
        if not incident:
            raise NotFoundError(f"Incident {incident_id} not found")

        service_name = (
            incident.service_health.service_name if incident.service_health else None
        )
        log_result = await self._log_repo.fetch_page(
            LogQueryFilters(service_name=service_name, page=1, size=50, sort="desc")
        )
        related_logs = [
            LogEventResponse(
                id=log.id,
                service_id=log.service_health_id,
                timestamp=log.event_timestamp,
                level=log.level,
                message=log.message,
                trace_id=log.trace_id,
                attributes=log.attributes,
                source=log.source,
                ingested_at=log.ingested_at,
            )
            for log in log_result.items
        ]

        analysis = None
        if incident.analysis_summary:
            analysis = IncidentAnalysisResponse(
                id=incident.id,
                incident_id=incident.id,
                summary=incident.analysis_summary,
                root_cause_hypothesis=incident.root_cause_hypothesis or "",
                recommended_actions=incident.recommended_actions or [],
                model_used=incident.ai_model or "unknown",
                tokens_used=incident.ai_tokens_used,
                generated_at=incident.analyzed_at or incident.detected_at,
            )

        return IncidentDetailResponse(
            **incident_to_response(incident).model_dump(),
            analysis=analysis,
            related_logs=related_logs,
        )

    async def update_status(self, incident_id: UUID, status: str) -> IncidentResponse:
        incident = await self._incident_repo.update_status(incident_id, status)
        if not incident:
            raise NotFoundError(f"Incident {incident_id} not found")
        return incident_to_response(incident)
