"""Health metrics and dashboard service."""

from datetime import timedelta
from uuid import UUID

from app.repositories.log_repository import LogRepository
from app.repositories.metrics_repository import MetricsRepository
from app.repositories.service_repository import ServiceRepository
from app.schemas.metrics import OverviewResponse, ServiceHealthResponse, TimeseriesResponse
from app.utils.datetime import utc_now


class HealthMetricsService:
    def __init__(
        self,
        metrics_repo: MetricsRepository,
        log_repo: LogRepository,
    ) -> None:
        self._metrics_repo = metrics_repo
        self._log_repo = log_repo
        self._service_repo = ServiceRepository(log_repo._session)

    async def get_overview(self) -> OverviewResponse:
        services = await self._metrics_repo.list_active_services()

        service_health: list[ServiceHealthResponse] = []
        total_error_rate = 0.0
        total_logs = 0

        for service in services:
            error_rate = float(service.error_rate)
            total_error_rate += error_rate
            total_logs += service.total_logs_24h

            service_health.append(
                ServiceHealthResponse(
                    service_id=service.id,
                    service_name=service.service_name,
                    health_score=float(service.health_score),
                    error_rate=error_rate,
                    open_incidents=service.open_incidents_count,
                    status=service.health_status,
                )
            )

        avg_error_rate = total_error_rate / len(services) if services else 0.0
        open_incidents = sum(s.open_incidents_count for s in services)

        return OverviewResponse(
            total_services=len(services),
            open_incidents=open_incidents,
            total_logs_24h=total_logs,
            avg_error_rate=avg_error_rate,
            services=service_health,
        )

    async def get_timeseries(
        self,
        service_id: UUID,
        *,
        granularity_minutes: int = 5,
        hours: int = 24,
    ) -> TimeseriesResponse:
        return TimeseriesResponse(
            service_id=service_id,
            granularity_minutes=granularity_minutes,
            points=[],
        )

    async def get_service_health(self, service_id: UUID) -> ServiceHealthResponse:
        service = await self._service_repo.get_by_id(service_id)
        if not service:
            raise ValueError(f"Service {service_id} not found")

        now = utc_now()
        window = await self._log_repo.aggregate_window(
            service_id, 5, now - timedelta(minutes=5), now
        )

        return ServiceHealthResponse(
            service_id=service.id,
            service_name=service.service_name,
            health_score=max(0, 100 - (window.error_rate * 100)),
            error_rate=window.error_rate,
            open_incidents=service.open_incidents_count,
            status=self._health_status(window.error_rate),
        )

    @staticmethod
    def _health_status(error_rate: float) -> str:
        if error_rate >= 0.1:
            return "critical"
        if error_rate >= 0.05:
            return "degraded"
        return "healthy"
