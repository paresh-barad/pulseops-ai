"""Webhook event API routes."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.core.deps import get_webhook_repository, get_webhook_service, verify_api_key
from app.repositories.webhook_repository import WebhookRepository
from app.schemas.webhooks import (
    WebhookDeliveryListResponse,
    WebhookDeliveryResponse,
    WebhookTestRequest,
)
from app.services.webhook_service import WebhookService

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


@router.get("/events", response_model=WebhookDeliveryListResponse, summary="List webhook events")
async def list_webhook_events(
    incident_id: Annotated[UUID | None, Query()] = None,
    alert_id: Annotated[UUID | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    repo: WebhookRepository = Depends(get_webhook_repository),
) -> WebhookDeliveryListResponse:
    items = await repo.list_events(incident_id=incident_id, alert_id=alert_id, limit=limit)
    return WebhookDeliveryListResponse(
        items=[
            WebhookDeliveryResponse(
                id=e.id,
                webhook_endpoint_id=e.id,
                incident_id=e.incident_id,
                alert_id=e.alert_id,
                status=e.status,
                http_status=e.http_status,
                payload=e.payload,
                response_body=e.response_body,
                attempt=e.attempt,
                delivered_at=e.delivered_at,
            )
            for e in items
        ],
        has_more=False,
    )


@router.post(
    "/test",
    response_model=list[WebhookDeliveryResponse],
    summary="Send test webhook for an incident",
    dependencies=[Depends(verify_api_key)],
)
async def test_webhook(
    body: WebhookTestRequest,
    service: WebhookService = Depends(get_webhook_service),
) -> list[WebhookDeliveryResponse]:
    return await service.notify_incident(
        body.incident_id,
        endpoint_url=body.endpoint_url,
        endpoint_name=body.endpoint_name,
    )
