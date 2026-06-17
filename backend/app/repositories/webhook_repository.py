"""Webhook event repository implementation."""

from uuid import UUID

from sqlalchemy import select

from app.models.webhook_event import WebhookEvent
from app.repositories.base import BaseRepository


class WebhookRepository(BaseRepository):
    async def create_event(self, event: WebhookEvent) -> WebhookEvent:
        self._session.add(event)
        await self._session.flush()
        return event

    async def get_event(self, event_id: UUID) -> WebhookEvent | None:
        result = await self._session.execute(
            select(WebhookEvent).where(
                WebhookEvent.id == event_id,
                WebhookEvent.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def list_events(
        self,
        *,
        incident_id: UUID | None = None,
        alert_id: UUID | None = None,
        limit: int = 50,
    ) -> list[WebhookEvent]:
        stmt = (
            select(WebhookEvent)
            .where(WebhookEvent.is_deleted.is_(False))
            .order_by(WebhookEvent.created_at.desc())
            .limit(limit)
        )

        if incident_id:
            stmt = stmt.where(WebhookEvent.incident_id == incident_id)
        if alert_id:
            stmt = stmt.where(WebhookEvent.alert_id == alert_id)

        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def list_pending(self, limit: int = 100) -> list[WebhookEvent]:
        result = await self._session.execute(
            select(WebhookEvent)
            .where(
                WebhookEvent.status == "pending",
                WebhookEvent.is_deleted.is_(False),
            )
            .order_by(WebhookEvent.scheduled_at)
            .limit(limit)
        )
        return list(result.scalars().all())

    # Legacy method aliases
    async def create_delivery(self, delivery: WebhookEvent) -> WebhookEvent:
        return await self.create_event(delivery)

    async def list_deliveries(
        self,
        *,
        incident_id: UUID | None = None,
        endpoint_id: UUID | None = None,
        limit: int = 50,
    ) -> list[WebhookEvent]:
        return await self.list_events(incident_id=incident_id, limit=limit)
