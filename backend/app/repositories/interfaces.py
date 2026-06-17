"""Repository interfaces (Protocols)."""

from datetime import datetime
from typing import Any, Protocol
from uuid import UUID

from app.domain.value_objects import LogPageResult, LogQueryFilters, WindowMetrics
from app.models.alert import Alert
from app.models.incident import Incident
from app.models.log import Log
from app.models.service_health import ServiceHealth
from app.models.webhook_event import WebhookEvent
from app.schemas.logs import LogIngestRequest


class ServiceRepositoryProtocol(Protocol):
    async def get_by_name(self, name: str) -> ServiceHealth | None: ...
    async def get_by_id(self, service_id: UUID) -> ServiceHealth | None: ...
    async def upsert_by_name(self, name: str, environment: str = "production") -> ServiceHealth: ...
    async def list_all(self) -> list[ServiceHealth]: ...


class LogRepositoryProtocol(Protocol):
    async def create_one(self, service_health_id: UUID, event: LogIngestRequest) -> Log: ...
    async def create_many(
        self, service_health_id: UUID, events: list[LogIngestRequest]
    ) -> list[Log]: ...
    async def fetch_page(self, filters: LogQueryFilters) -> LogPageResult: ...
    async def aggregate_window(
        self, service_health_id: UUID, window_minutes: int, since: datetime, until: datetime
    ) -> WindowMetrics: ...


class IncidentRepositoryProtocol(Protocol):
    async def create(self, incident: Incident) -> Incident: ...
    async def get_by_id(self, incident_id: UUID) -> Incident | None: ...
    async def list(
        self,
        *,
        status: str | None = None,
        severity: str | None = None,
        service_id: UUID | None = None,
        limit: int = 50,
        cursor: str | None = None,
    ) -> tuple[list[Incident], str | None, bool]: ...
    async def update_status(self, incident_id: UUID, status: str) -> Incident | None: ...
    async def save_analysis(self, incident: Incident) -> Incident: ...
    async def count_open(self) -> int: ...


class WebhookRepositoryProtocol(Protocol):
    async def list_events(
        self,
        *,
        incident_id: UUID | None = None,
        alert_id: UUID | None = None,
        limit: int = 50,
    ) -> list[WebhookEvent]: ...
    async def create_event(self, event: WebhookEvent) -> WebhookEvent: ...


class MetricsRepositoryProtocol(Protocol):
    async def aggregate_window(
        self,
        *,
        service_health_id: UUID | None,
        since: datetime,
        until: datetime,
        window_minutes: int,
    ) -> WindowMetrics: ...
    async def aggregate_all_services(
        self, *, since: datetime, until: datetime
    ) -> list: ...
    async def aggregate_trend_buckets(
        self,
        *,
        service_health_id: UUID | None,
        since: datetime,
        until: datetime,
        interval_minutes: int,
    ) -> list: ...
    async def list_active_services(self) -> list[ServiceHealth]: ...
    async def get_by_service_name(self, service_name: str) -> ServiceHealth | None: ...
