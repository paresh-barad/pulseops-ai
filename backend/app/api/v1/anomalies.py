"""Anomaly detection API routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.core.deps import get_anomaly_service
from app.schemas.anomaly import AnomalyDetectRequest, AnomalyDetectResponse
from app.services.anomaly_service import AnomalyService

router = APIRouter(prefix="/anomalies", tags=["Anomalies"])


@router.post(
    "/detect",
    response_model=AnomalyDetectResponse,
    status_code=status.HTTP_200_OK,
    summary="Detect anomalies from historical log buckets",
    description=(
        "Runs moving average, z-score, and error spike detectors against supplied "
        "historical log buckets and returns a composite anomaly verdict."
    ),
)
async def detect_anomalies(
    payload: AnomalyDetectRequest,
    service: AnomalyService = Depends(get_anomaly_service),
) -> AnomalyDetectResponse:
    return await service.detect_from_request(payload)


@router.get(
    "/detect",
    response_model=AnomalyDetectResponse,
    summary="Detect anomalies for a service from stored logs",
)
async def detect_service_anomalies(
    service: Annotated[str, Query(description="Service name to analyze")],
    hours: Annotated[int, Query(ge=1, le=168, description="Historical lookback hours")] = 1,
    interval_minutes: Annotated[int, Query(ge=1, le=60, description="Bucket size in minutes")] = 5,
    anomaly_service: AnomalyService = Depends(get_anomaly_service),
) -> AnomalyDetectResponse:
    return await anomaly_service.detect_for_service(
        service,
        hours=hours,
        interval_minutes=interval_minutes,
    )
