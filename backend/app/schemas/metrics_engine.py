"""Metrics engine API schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class MetricsRates(BaseModel):
    logs_per_minute: float = Field(..., examples=[12.5])
    errors_per_minute: float = Field(..., examples=[0.4])
    warnings_per_minute: float = Field(..., examples=[1.2])
    error_percentage: float = Field(..., ge=0, le=100, examples=[3.2])
    health_score: float = Field(..., ge=0, le=100, examples=[92.5])
    anomaly_score: float = Field(..., ge=0, le=100, examples=[15.0])
    total_logs: int = Field(..., ge=0)
    total_errors: int = Field(..., ge=0)
    total_warnings: int = Field(..., ge=0)


class ServiceMetricsResponse(MetricsRates):
    service_id: UUID
    service_name: str
    status: str = Field(examples=["healthy", "degraded", "critical"])


class PlatformMetricsResponse(MetricsRates):
    total_services: int = Field(..., ge=0)


class MetricsSnapshotResponse(BaseModel):
    """GET /api/v1/metrics response."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "computed_at": "2026-06-17T10:35:00Z",
                    "window_minutes": 5,
                    "cached": False,
                    "platform": {
                        "logs_per_minute": 24.0,
                        "errors_per_minute": 1.2,
                        "warnings_per_minute": 2.4,
                        "error_percentage": 5.0,
                        "health_score": 88.5,
                        "anomaly_score": 12.0,
                        "total_logs": 120,
                        "total_errors": 6,
                        "total_warnings": 12,
                        "total_services": 3,
                    },
                    "services": [],
                }
            ]
        }
    )

    computed_at: datetime
    window_minutes: int
    cached: bool = False
    platform: PlatformMetricsResponse
    services: list[ServiceMetricsResponse]


class MetricsTrendPoint(MetricsRates):
    timestamp: datetime


class MetricsTrendsResponse(BaseModel):
    """GET /api/v1/metrics/trends response."""

    service: str | None = None
    service_id: UUID | None = None
    interval_minutes: int
    hours: int
    cached: bool = False
    points: list[MetricsTrendPoint]
