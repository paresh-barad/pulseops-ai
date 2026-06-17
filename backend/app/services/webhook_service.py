"""Webhook notification service."""

from typing import Any
from uuid import UUID

from app.core.config import Settings
from app.core.exceptions import NotFoundError
from app.core.logging import get_logger
from app.infrastructure.webhooks.dispatcher import WebhookDispatcher
from app.models.webhook_event import WebhookEvent
from app.repositories.alert_repository import AlertRepository
from app.repositories.incident_repository import IncidentRepository
from app.repositories.webhook_repository import WebhookRepository
from app.schemas.webhooks import WebhookDeliveryResponse
from app.utils.datetime import utc_now

logger = get_logger(__name__)


class WebhookService:
    def __init__(
        self,
        webhook_repo: WebhookRepository,
        incident_repo: IncidentRepository,
        settings: Settings,
        alert_repo: AlertRepository | None = None,
    ) -> None:
        self._webhook_repo = webhook_repo
        self._incident_repo = incident_repo
        self._alert_repo = alert_repo
        self._settings = settings
        self._dispatcher = WebhookDispatcher(settings)

    async def notify_alert(
        self,
        alert_id: UUID,
        *,
        endpoint_url: str,
        endpoint_name: str | None = None,
    ) -> list[WebhookDeliveryResponse]:
        if not self._alert_repo:
            raise RuntimeError("AlertRepository required for alert webhooks")

        alert = await self._alert_repo.get_by_id(alert_id)
        if not alert:
            raise NotFoundError(f"Alert {alert_id} not found")

        payload = {
            "event": "alert.firing",
            "alert_id": str(alert.id),
            "service_id": str(alert.service_health_id),
            "alert_type": alert.alert_type,
            "severity": alert.severity,
            "title": alert.title,
            "fired_at": alert.fired_at.isoformat(),
            "context": alert.context,
        }
        return [await self._dispatch_and_persist(
            service_health_id=alert.service_health_id,
            alert_id=alert.id,
            incident_id=alert.incident_id,
            event_type="alert.firing",
            endpoint_url=endpoint_url,
            endpoint_name=endpoint_name,
            payload=payload,
        )]

    async def notify_incident(
        self,
        incident_id: UUID,
        *,
        endpoint_url: str,
        endpoint_name: str | None = None,
    ) -> list[WebhookDeliveryResponse]:
        incident = await self._incident_repo.get_by_id(incident_id)
        if not incident:
            raise NotFoundError(f"Incident {incident_id} not found")

        payload = self._build_payload(incident)
        saved = await self._dispatch_and_persist(
            service_health_id=incident.service_health_id,
            alert_id=None,
            incident_id=incident.id,
            event_type="incident.created",
            endpoint_url=endpoint_url,
            endpoint_name=endpoint_name,
            payload=payload,
        )

        logger.info("webhook_notification_sent", incident_id=str(incident_id))
        return [saved]

    async def _dispatch_and_persist(
        self,
        *,
        service_health_id: UUID,
        alert_id: UUID | None,
        incident_id: UUID | None,
        event_type: str,
        endpoint_url: str,
        endpoint_name: str | None,
        payload: dict[str, Any],
    ) -> WebhookDeliveryResponse:
        result = await self._dispatcher.dispatch(endpoint_url, payload)
        status = (
            "simulated"
            if result.simulated
            else ("delivered" if result.success else "failed")
        )

        event = WebhookEvent(
            service_health_id=service_health_id,
            alert_id=alert_id,
            incident_id=incident_id,
            event_type=event_type,
            endpoint_name=endpoint_name,
            endpoint_url=endpoint_url,
            status=status,
            http_status=result.http_status,
            payload=payload,
            response_body=result.response_body,
            error_message=result.error,
            simulation_mode=result.simulated,
            delivered_at=utc_now() if result.success else None,
        )
        saved = await self._webhook_repo.create_event(event)
        return self._to_response(saved)

    def _to_response(self, event: WebhookEvent) -> WebhookDeliveryResponse:
        return WebhookDeliveryResponse(
            id=event.id,
            webhook_endpoint_id=event.id,
            incident_id=event.incident_id,
            alert_id=event.alert_id,
            status=event.status,
            http_status=event.http_status,
            payload=event.payload,
            response_body=event.response_body,
            attempt=event.attempt,
            delivered_at=event.delivered_at,
        )

    def _build_payload(self, incident: Any) -> dict[str, Any]:
        return {
            "event": "incident.created",
            "incident_id": str(incident.id),
            "title": incident.title,
            "severity": incident.severity,
            "status": incident.status,
            "detection_type": incident.detection_type,
            "detected_at": incident.detected_at.isoformat(),
            "detection_context": incident.detection_context,
        }
