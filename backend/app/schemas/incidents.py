"""Incident schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import IncidentSeverity, IncidentStatus
from app.schemas.common import ORMModel, PaginatedResponse
from app.schemas.logs import LogEventResponse


class IncidentAnalysisResponse(ORMModel):
    id: UUID
    incident_id: UUID
    summary: str
    root_cause_hypothesis: str
    recommended_actions: list[str]
    model_used: str
    tokens_used: int | None
    generated_at: datetime


class IncidentResponse(ORMModel):
    id: UUID
    service_id: UUID = Field(validation_alias="service_health_id")
    title: str
    severity: str
    status: str
    detection_type: str
    detection_context: dict[str, Any]
    detected_at: datetime
    resolved_at: datetime | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


def incident_to_response(incident) -> IncidentResponse:
    return IncidentResponse(
        id=incident.id,
        service_id=incident.service_health_id,
        title=incident.title,
        severity=incident.severity,
        status=incident.status,
        detection_type=incident.detection_type,
        detection_context=incident.detection_context,
        detected_at=incident.detected_at,
        resolved_at=incident.resolved_at,
        created_at=incident.created_at,
    )


class IncidentDetailResponse(IncidentResponse):
    analysis: IncidentAnalysisResponse | None = None
    related_logs: list[LogEventResponse] = Field(default_factory=list)


class IncidentUpdate(BaseModel):
    status: IncidentStatus


class IncidentQueryParams(BaseModel):
    status: IncidentStatus | None = None
    severity: IncidentSeverity | None = None
    service_id: UUID | None = None
    cursor: str | None = None
    limit: int = Field(default=50, ge=1, le=200)


IncidentListResponse = PaginatedResponse[IncidentResponse]
