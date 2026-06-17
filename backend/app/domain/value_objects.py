"""Domain value objects."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

from app.models.log import Log


@dataclass(frozen=True)
class WindowMetrics:
    service_id: UUID
    window_start: datetime
    window_minutes: int
    total_count: int
    error_count: int
    warn_count: int

    @property
    def error_rate(self) -> float:
        if self.total_count == 0:
            return 0.0
        return self.error_count / self.total_count


@dataclass(frozen=True)
class DetectionResult:
    triggered: bool
    detection_type: str
    severity: str
    title: str
    context: dict


@dataclass(frozen=True)
class LogQueryFilters:
    """Filter and pagination criteria for log retrieval."""

    page: int = 1
    size: int = 50
    sort: Literal["asc", "desc"] = "desc"
    service_name: str | None = None
    level: str | None = None
    from_time: datetime | None = None
    to_time: datetime | None = None


@dataclass
class LogPageResult:
    """Paginated log query result from the repository."""

    items: list[Log]
    service_names: dict[UUID, str]
    total: int
    page: int
    size: int


@dataclass(frozen=True)
class ServiceAggregationRow:
    service_health_id: UUID
    service_name: str
    total_count: int
    error_count: int
    warn_count: int


@dataclass(frozen=True)
class TrendBucketRow:
    bucket_start: datetime
    total_count: int
    error_count: int
    warn_count: int
