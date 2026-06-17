"""Log retrieval query schemas."""

from datetime import datetime
from math import ceil
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.domain.enums import LogLevel, SortOrder
from app.domain.validation import normalize_log_level, normalize_service_name
from app.schemas.logs import LogEventResponse

DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 200


class LogRetrievalQuery(BaseModel):
    """Query parameters for GET /api/v1/logs."""

    model_config = ConfigDict(populate_by_name=True)

    service: str | None = Field(
        default=None,
        description="Filter by service name",
        examples=["auth-service"],
    )
    level: LogLevel | None = Field(
        default=None,
        description="Filter by log level",
        examples=["ERROR"],
    )
    from_: datetime | None = Field(
        default=None,
        alias="from",
        description="Inclusive start of event timestamp range (ISO 8601)",
        examples=["2026-06-17T00:00:00Z"],
    )
    to: datetime | None = Field(
        default=None,
        description="Inclusive end of event timestamp range (ISO 8601)",
        examples=["2026-06-17T23:59:59Z"],
    )
    page: int = Field(default=1, ge=1, description="Page number (1-based)", examples=[1])
    size: int = Field(
        default=DEFAULT_PAGE_SIZE,
        ge=1,
        le=MAX_PAGE_SIZE,
        description="Number of records per page",
        examples=[50],
    )
    sort: SortOrder = Field(
        default=SortOrder.DESC,
        description="Sort by event timestamp ascending or descending",
        examples=["desc"],
    )

    @field_validator("service")
    @classmethod
    def validate_service(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return normalize_service_name(value)

    @field_validator("level", mode="before")
    @classmethod
    def validate_level(cls, value: str | LogLevel | None) -> LogLevel | None:
        if value is None:
            return None
        return LogLevel(normalize_log_level(value))

    @model_validator(mode="after")
    def validate_date_range(self) -> "LogRetrievalQuery":
        if self.from_ and self.to and self.from_ > self.to:
            raise ValueError("'from' must be earlier than or equal to 'to'")
        return self

    @property
    def sort_value(self) -> Literal["asc", "desc"]:
        return self.sort.value


class LogEventListItem(LogEventResponse):
    """Log event with resolved service name for list responses."""

    service: str = Field(..., description="Service name", examples=["auth-service"])


class LogPageResponse(BaseModel):
    """Paginated log list response."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "items": [
                        {
                            "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
                            "service": "auth-service",
                            "service_id": "3fa85f64-5717-4562-b3fc-2c963f66afa7",
                            "timestamp": "2026-06-17T10:30:00Z",
                            "level": "ERROR",
                            "message": "database timeout",
                            "trace_id": None,
                            "attributes": {},
                            "source": "backend",
                            "ingested_at": "2026-06-17T10:30:01Z",
                        }
                    ],
                    "page": 1,
                    "size": 50,
                    "total": 1,
                    "pages": 1,
                    "sort": "desc",
                }
            ]
        }
    )

    items: list[LogEventListItem]
    page: int = Field(..., ge=1, examples=[1])
    size: int = Field(..., ge=1, examples=[50])
    total: int = Field(..., ge=0, examples=[128])
    pages: int = Field(..., ge=0, examples=[3])
    sort: Literal["asc", "desc"] = Field(..., examples=["desc"])

    @classmethod
    def from_result(
        cls,
        *,
        items: list[LogEventListItem],
        page: int,
        size: int,
        total: int,
        sort: Literal["asc", "desc"],
    ) -> "LogPageResponse":
        pages = ceil(total / size) if total > 0 else 0
        return cls(items=items, page=page, size=size, total=total, pages=pages, sort=sort)
