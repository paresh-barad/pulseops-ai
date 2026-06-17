"""Log ingestion schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.domain.enums import LogLevel
from app.domain.validation import (
    normalize_log_level,
    normalize_service_name,
    validate_message,
    validate_metadata,
    validate_source,
)
from app.schemas.common import ORMModel, PaginatedResponse
from app.utils.datetime import utc_now


class LogIngestRequest(BaseModel):
    """Single log ingestion payload."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "service": "auth-service",
                    "level": "ERROR",
                    "message": "database timeout",
                    "source": "backend",
                    "metadata": {},
                }
            ]
        }
    )

    service: str = Field(..., min_length=1, max_length=128, examples=["auth-service"])
    level: LogLevel = Field(..., examples=["ERROR"])
    message: str = Field(..., min_length=1, examples=["database timeout"])
    source: str | None = Field(default=None, max_length=256, examples=["backend"])
    metadata: dict[str, Any] = Field(default_factory=dict, examples=[{}])
    timestamp: datetime | None = Field(
        default=None,
        description="Event timestamp; defaults to server time if omitted",
    )
    trace_id: str | None = Field(default=None, max_length=64)

    @field_validator("service")
    @classmethod
    def validate_service(cls, value: str) -> str:
        return normalize_service_name(value)

    @field_validator("level", mode="before")
    @classmethod
    def validate_level(cls, value: str | LogLevel) -> LogLevel:
        return LogLevel(normalize_log_level(value))

    @field_validator("message")
    @classmethod
    def validate_message_field(cls, value: str) -> str:
        return validate_message(value)

    @field_validator("metadata")
    @classmethod
    def validate_metadata_field(cls, value: dict[str, Any]) -> dict[str, Any]:
        return validate_metadata(value)

    @field_validator("source")
    @classmethod
    def validate_source_field(cls, value: str | None) -> str | None:
        return validate_source(value)

    @property
    def event_timestamp(self) -> datetime:
        return self.timestamp or utc_now()


class LogEventCreate(LogIngestRequest):
    """Alias retained for batch ingestion and internal service use."""


class LogEventBatchCreate(BaseModel):
    events: list[LogIngestRequest] = Field(..., min_length=1, max_length=500)


class LogIngestResponse(BaseModel):
    """Response for a single ingested log event."""

    id: UUID
    service: str
    level: str
    ingested_at: datetime
    status: str = Field(default="accepted", examples=["accepted"])


class LogIngestBatchResponse(BaseModel):
    ingested_count: int
    log_ids: list[UUID]
    status: str = "accepted"


class LogEventResponse(ORMModel):
    id: UUID
    service_id: UUID = Field(validation_alias="service_health_id")
    timestamp: datetime = Field(validation_alias="event_timestamp")
    level: str
    message: str
    trace_id: str | None
    attributes: dict[str, Any]
    source: str | None
    ingested_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class LogQueryParams(BaseModel):
    model_config = ConfigDict(extra="ignore")

    service: str | None = None
    level: LogLevel | None = None
    trace_id: str | None = None
    q: str | None = None
    from_: datetime | None = Field(default=None, alias="from")
    to: datetime | None = None
    cursor: str | None = None
    limit: int = Field(default=50, ge=1, le=500)


LogListResponse = PaginatedResponse[LogEventResponse]
