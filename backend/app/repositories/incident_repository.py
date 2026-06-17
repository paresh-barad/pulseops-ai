"""Incident repository implementation."""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.models.incident import Incident
from app.repositories.base import BaseRepository
from app.utils.datetime import utc_now
from app.utils.pagination import decode_cursor, encode_cursor


class IncidentRepository(BaseRepository):
    async def create(self, incident: Incident) -> Incident:
        self._session.add(incident)
        await self._session.flush()
        return incident

    async def get_by_id(self, incident_id: UUID) -> Incident | None:
        result = await self._session.execute(
            select(Incident)
            .options(
                selectinload(Incident.service_health),
                selectinload(Incident.linked_alert),
            )
            .where(Incident.id == incident_id, Incident.is_deleted.is_(False))
        )
        return result.scalar_one_or_none()

    async def list(
        self,
        *,
        status: str | None = None,
        severity: str | None = None,
        service_id: UUID | None = None,
        limit: int = 50,
        cursor: str | None = None,
    ) -> tuple[list[Incident], str | None, bool]:
        stmt = select(Incident).where(Incident.is_deleted.is_(False))

        if status:
            stmt = stmt.where(Incident.status == status)
        if severity:
            stmt = stmt.where(Incident.severity == severity)
        if service_id:
            stmt = stmt.where(Incident.service_health_id == service_id)
        if cursor:
            cursor_data = decode_cursor(cursor)
            stmt = stmt.where(Incident.detected_at < cursor_data["detected_at"])

        stmt = stmt.order_by(Incident.detected_at.desc()).limit(limit + 1)
        result = await self._session.execute(stmt)
        rows = list(result.scalars().all())

        has_more = len(rows) > limit
        items = rows[:limit]
        next_cursor = None
        if has_more and items:
            next_cursor = encode_cursor({"detected_at": items[-1].detected_at.isoformat()})

        return items, next_cursor, has_more

    async def update_status(self, incident_id: UUID, status: str) -> Incident | None:
        incident = await self.get_by_id(incident_id)
        if not incident:
            return None

        incident.status = status
        if status == "resolved":
            incident.resolved_at = utc_now()
        await self._session.flush()
        return incident

    async def save_analysis(self, incident: Incident) -> Incident:
        incident.analyzed_at = utc_now()
        await self._session.flush()
        return incident

    async def count_open(self) -> int:
        result = await self._session.execute(
            select(func.count())
            .select_from(Incident)
            .where(Incident.status != "resolved", Incident.is_deleted.is_(False))
        )
        return result.scalar_one()
