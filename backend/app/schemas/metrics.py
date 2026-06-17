"""Metrics and service health schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import ORMModel


class ServiceResponse(ORMModel):
    id: UUID
    name: str = Field(validation_alias="service_name")
    environment: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class ServiceHealthResponse(BaseModel):
    service_id: UUID
    service_name: str
    health_score: float = Field(ge=0, le=100)
    error_rate: float
    open_incidents: int
    status: str = Field(examples=["healthy", "degraded", "critical"])


class MetricPoint(BaseModel):
    timestamp: datetime
    total_count: int
    error_count: int
    warn_count: int
    error_rate: float


class TimeseriesResponse(BaseModel):
    service_id: UUID
    granularity_minutes: int
    points: list[MetricPoint]


class OverviewResponse(BaseModel):
    total_services: int
    open_incidents: int
    total_logs_24h: int
    avg_error_rate: float
    services: list[ServiceHealthResponse]
