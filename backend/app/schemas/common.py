"""Common schema types."""

from datetime import datetime
from typing import Any, Generic, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ErrorResponse(BaseModel):
    type: str
    title: str
    status: int
    detail: str
    request_id: str | None = None
    details: dict[str, Any] | None = None


class HealthResponse(BaseModel):
    status: str = Field(examples=["ok"])
    version: str
    environment: str


class ReadyResponse(BaseModel):
    status: str = Field(examples=["ready"])
    database: str = Field(examples=["connected"])


class PaginationParams(BaseModel):
    cursor: str | None = None
    limit: int = Field(default=50, ge=1, le=500)


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    next_cursor: str | None = None
    has_more: bool = False
    total: int | None = None


class TimestampSchema(BaseModel):
    created_at: datetime
    updated_at: datetime | None = None
