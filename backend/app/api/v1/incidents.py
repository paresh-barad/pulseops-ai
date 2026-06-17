"""Incident API routes."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.core.deps import get_analysis_service, get_incident_service
from app.schemas.incidents import (
    IncidentAnalysisResponse,
    IncidentDetailResponse,
    IncidentListResponse,
    IncidentResponse,
    IncidentUpdate,
)
from app.services.analysis_service import AnalysisService
from app.services.incident_service import IncidentService

router = APIRouter(prefix="/incidents", tags=["Incidents"])


@router.get("", response_model=IncidentListResponse, summary="List incidents")
async def list_incidents(
    status_filter: Annotated[str | None, Query(alias="status")] = None,
    severity: Annotated[str | None, Query()] = None,
    service_id: Annotated[UUID | None, Query()] = None,
    cursor: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    service: IncidentService = Depends(get_incident_service),
) -> IncidentListResponse:
    return await service.list_incidents(
        status=status_filter,
        severity=severity,
        service_id=service_id,
        limit=limit,
        cursor=cursor,
    )


@router.get("/{incident_id}", response_model=IncidentDetailResponse, summary="Get incident detail")
async def get_incident(
    incident_id: UUID,
    service: IncidentService = Depends(get_incident_service),
) -> IncidentDetailResponse:
    return await service.get_incident(incident_id)


@router.patch("/{incident_id}", response_model=IncidentResponse, summary="Update incident status")
async def update_incident(
    incident_id: UUID,
    body: IncidentUpdate,
    service: IncidentService = Depends(get_incident_service),
) -> IncidentResponse:
    return await service.update_status(incident_id, body.status.value)


@router.post(
    "/{incident_id}/analyze",
    response_model=IncidentAnalysisResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Trigger AI incident analysis",
)
async def analyze_incident(
    incident_id: UUID,
    service: AnalysisService = Depends(get_analysis_service),
) -> IncidentAnalysisResponse:
    return await service.analyze_incident(incident_id)
