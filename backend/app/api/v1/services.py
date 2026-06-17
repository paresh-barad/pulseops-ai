"""Service registry API routes."""

from uuid import UUID

from fastapi import APIRouter, Depends

from app.core.deps import get_health_metrics_service
from app.core.exceptions import NotFoundError
from app.repositories.service_repository import ServiceRepository
from app.repositories.log_repository import LogRepository
from app.core.deps import get_log_repository
from app.schemas.metrics import ServiceHealthResponse, ServiceResponse
from app.services.health_metrics_service import HealthMetricsService

router = APIRouter(prefix="/services", tags=["Services"])


@router.get("", response_model=list[ServiceResponse], summary="List registered services")
async def list_services(
    log_repo: LogRepository = Depends(get_log_repository),
) -> list[ServiceResponse]:
    repo = ServiceRepository(log_repo._session)
    services = await repo.list_all()
    return [ServiceResponse.model_validate(s) for s in services]


@router.get("/{service_id}", response_model=ServiceHealthResponse, summary="Get service detail")
async def get_service(
    service_id: UUID,
    log_repo: LogRepository = Depends(get_log_repository),
    metrics_service: HealthMetricsService = Depends(get_health_metrics_service),
) -> ServiceHealthResponse:
    repo = ServiceRepository(log_repo._session)
    service = await repo.get_by_id(service_id)
    if not service:
        raise NotFoundError(f"Service {service_id} not found")
    return await metrics_service.get_service_health(service_id)
