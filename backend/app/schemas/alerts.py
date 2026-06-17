"""Alert API schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import ORMModel, PaginatedResponse
from app.schemas.ai import AIAnalyzeResponse
from app.schemas.incidents import IncidentResponse, incident_to_response
from app.schemas.webhooks import WebhookDeliveryResponse


class AlertResponse(ORMModel):
    id: UUID
    service_id: UUID = Field(validation_alias="service_health_id")
    incident_id: UUID | None
    alert_type: str
    severity: str
    status: str
    title: str
    description: str | None
    context: dict[str, Any]
    fired_at: datetime
    resolved_at: datetime | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


def alert_to_response(alert) -> AlertResponse:
    return AlertResponse(
        id=alert.id,
        service_id=alert.service_health_id,
        incident_id=alert.incident_id,
        alert_type=alert.alert_type,
        severity=alert.severity,
        status=alert.status,
        title=alert.title,
        description=alert.description,
        context=alert.context,
        fired_at=alert.fired_at,
        resolved_at=alert.resolved_at,
        created_at=alert.created_at,
    )


class AlertTestRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "service": "auth-service",
                    "endpoint_url": "https://hooks.example.com/pulseops",
                    "force": True,
                }
            ]
        }
    )

    service: str = Field(..., min_length=1, max_length=128)
    endpoint_url: str | None = None
    force: bool = Field(
        default=True,
        description="Bypass score threshold and deduplication for pipeline testing",
    )


class AlertWorkflowResponse(BaseModel):
    """Full escalation result: alert, webhook, incident, and AI analysis."""

    alert: AlertResponse
    incident: IncidentResponse
    webhook_events: list[WebhookDeliveryResponse]
    analysis: AIAnalyzeResponse


AlertListResponse = PaginatedResponse[AlertResponse]
