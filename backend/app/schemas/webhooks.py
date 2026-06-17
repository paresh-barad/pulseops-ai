"""Webhook schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, HttpUrl

from app.schemas.common import ORMModel, PaginatedResponse


class WebhookEndpointCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    url: HttpUrl
    secret: str | None = None
    is_active: bool = True
    event_filters: dict[str, Any] = Field(default_factory=dict)


class WebhookEndpointUpdate(BaseModel):
    name: str | None = None
    url: HttpUrl | None = None
    secret: str | None = None
    is_active: bool | None = None
    event_filters: dict[str, Any] | None = None


class WebhookEndpointResponse(ORMModel):
    id: UUID
    name: str
    url: str
    is_active: bool
    event_filters: dict[str, Any]
    created_at: datetime


class WebhookDeliveryResponse(ORMModel):
    id: UUID
    webhook_endpoint_id: UUID
    incident_id: UUID | None
    alert_id: UUID | None = None
    status: str
    http_status: int | None
    payload: dict[str, Any]
    response_body: dict[str, Any] | None
    attempt: int
    delivered_at: datetime | None


class WebhookTestRequest(BaseModel):
    incident_id: UUID
    endpoint_url: str
    endpoint_name: str | None = None


WebhookDeliveryListResponse = PaginatedResponse[WebhookDeliveryResponse]
