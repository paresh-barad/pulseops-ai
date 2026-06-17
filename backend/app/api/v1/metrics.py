"""Metrics API routes."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.core.deps import get_health_metrics_service, get_metrics_service
from app.schemas.metrics import OverviewResponse, ServiceHealthResponse, TimeseriesResponse
from app.schemas.metrics_engine import MetricsSnapshotResponse, MetricsTrendsResponse
from app.services.health_metrics_service import HealthMetricsService
from app.services.metrics_service import MetricsService

router = APIRouter(prefix="/metrics", tags=["Metrics"])

Granularity = Literal[1, 5, 15, 60]


@router.get(
    "",
    response_model=MetricsSnapshotResponse,
    summary="Get computed metrics snapshot",
    description=(
        "Returns logs/errors/warnings per minute, error percentage, health score, "
        "and anomaly score for the platform and each active service."
    ),
)
async def get_metrics(
    service: Annotated[str | None, Query(description="Filter to a single service")] = None,
    window_minutes: Annotated[
        int, Query(ge=1, le=60, description="Rolling window size in minutes")
    ] = 5,
    metrics_service: MetricsService = Depends(get_metrics_service),
) -> MetricsSnapshotResponse:
    return await metrics_service.get_metrics(
        service_name=service,
        window_minutes=window_minutes,
    )


@router.get(
    "/trends",
    response_model=MetricsTrendsResponse,
    summary="Get metrics trends over time",
    description="Returns time-bucketed metrics suitable for charting error rates and throughput.",
)
async def get_metrics_trends(
    service: Annotated[str | None, Query(description="Filter to a single service")] = None,
    hours: Annotated[int, Query(ge=1, le=168, description="Lookback period in hours")] = 1,
    interval_minutes: Annotated[
        Granularity, Query(description="Bucket interval in minutes")
    ] = 1,
    metrics_service: MetricsService = Depends(get_metrics_service),
) -> MetricsTrendsResponse:
    return await metrics_service.get_trends(
        service_name=service,
        hours=hours,
        interval_minutes=interval_minutes,
    )


# --- Legacy endpoints (backward compatible) ---


@router.get("/overview", response_model=OverviewResponse, summary="Platform health overview")
async def metrics_overview(
    service: HealthMetricsService = Depends(get_health_metrics_service),
) -> OverviewResponse:
    return await service.get_overview()


@router.get(
    "/services/{service_id}/timeseries",
    response_model=TimeseriesResponse,
    summary="Service metrics timeseries",
)
async def service_timeseries(
    service_id: UUID,
    granularity: Annotated[Granularity, Query()] = 5,
    hours: Annotated[int, Query(ge=1, le=168)] = 24,
    metrics_service: HealthMetricsService = Depends(get_health_metrics_service),
) -> TimeseriesResponse:
    return await metrics_service.get_timeseries(
        service_id,
        granularity_minutes=granularity,
        hours=hours,
    )


@router.get(
    "/services/{service_id}/health",
    response_model=ServiceHealthResponse,
    summary="Current service health",
)
async def service_health(
    service_id: UUID,
    metrics_service: HealthMetricsService = Depends(get_health_metrics_service),
) -> ServiceHealthResponse:
    return await metrics_service.get_service_health(service_id)
