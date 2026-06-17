"""Alert repository implementation."""

from uuid import UUID

from sqlalchemy import func, select

from app.models.alert import Alert
from app.repositories.base import BaseRepository
from app.utils.pagination import decode_cursor, encode_cursor


class AlertRepository(BaseRepository):
    async def create(self, alert: Alert) -> Alert:
        self._session.add(alert)
        await self._session.flush()
        return alert

    async def get_by_id(self, alert_id: UUID) -> Alert | None:
        result = await self._session.execute(
            select(Alert).where(Alert.id == alert_id, Alert.is_deleted.is_(False))
        )
        return result.scalar_one_or_none()

    async def list_open(
        self,
        *,
        service_health_id: UUID | None = None,
        limit: int = 50,
        cursor: str | None = None,
    ) -> tuple[list[Alert], str | None, bool]:
        stmt = select(Alert).where(
            Alert.status == "firing",
            Alert.is_deleted.is_(False),
        )

        if service_health_id:
            stmt = stmt.where(Alert.service_health_id == service_health_id)
        if cursor:
            cursor_data = decode_cursor(cursor)
            stmt = stmt.where(Alert.fired_at < cursor_data["fired_at"])

        stmt = stmt.order_by(Alert.fired_at.desc()).limit(limit + 1)
        result = await self._session.execute(stmt)
        rows = list(result.scalars().all())

        has_more = len(rows) > limit
        items = rows[:limit]
        next_cursor = None
        if has_more and items:
            next_cursor = encode_cursor({"fired_at": items[-1].fired_at.isoformat()})

        return items, next_cursor, has_more

    async def count_open(self) -> int:
        result = await self._session.execute(
            select(func.count())
            .select_from(Alert)
            .where(Alert.status == "firing", Alert.is_deleted.is_(False))
        )
        return result.scalar_one()

    async def list_alerts(
        self,
        *,
        status: str | None = None,
        service_health_id: UUID | None = None,
        limit: int = 50,
        cursor: str | None = None,
    ) -> tuple[list[Alert], str | None, bool]:
        stmt = select(Alert).where(Alert.is_deleted.is_(False))

        if status:
            stmt = stmt.where(Alert.status == status)
        if service_health_id:
            stmt = stmt.where(Alert.service_health_id == service_health_id)
        if cursor:
            cursor_data = decode_cursor(cursor)
            stmt = stmt.where(Alert.fired_at < cursor_data["fired_at"])

        stmt = stmt.order_by(Alert.fired_at.desc()).limit(limit + 1)
        result = await self._session.execute(stmt)
        rows = list(result.scalars().all())

        has_more = len(rows) > limit
        items = rows[:limit]
        next_cursor = None
        if has_more and items:
            next_cursor = encode_cursor({"fired_at": items[-1].fired_at.isoformat()})

        return items, next_cursor, has_more

    async def save(self, alert: Alert) -> Alert:
        await self._session.flush()
        return alert

    async def has_open_anomaly(self, service_health_id: UUID) -> bool:
        result = await self._session.execute(
            select(func.count())
            .select_from(Alert)
            .where(
                Alert.service_health_id == service_health_id,
                Alert.status == "firing",
                Alert.alert_type == "anomaly_composite",
                Alert.is_deleted.is_(False),
            )
        )
        return (result.scalar_one() or 0) > 0
