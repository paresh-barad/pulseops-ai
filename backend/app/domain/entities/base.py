"""Domain entity definitions (pure business objects)."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID


@dataclass
class ServiceEntity:
    id: UUID
    name: str
    environment: str
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class LogEventEntity:
    id: UUID
    service_id: UUID
    timestamp: datetime
    level: str
    message: str
    trace_id: str | None = None
    attributes: dict[str, Any] = field(default_factory=dict)
    source: str | None = None
    ingested_at: datetime | None = None


@dataclass
class IncidentEntity:
    id: UUID
    service_id: UUID
    title: str
    severity: str
    status: str
    detection_type: str
    detection_context: dict[str, Any]
    detected_at: datetime
    resolved_at: datetime | None = None
    created_at: datetime | None = None
