"""Log retrieval service — query orchestration and response mapping."""

import math

from app.core.exceptions import ValidationError as AppValidationError
from app.core.logging import get_logger
from app.domain.value_objects import LogQueryFilters
from app.repositories.log_repository import LogRepository
from app.schemas.log_retrieval import LogEventListItem, LogPageResponse, LogRetrievalQuery

logger = get_logger(__name__)


class LogRetrievalService:
    def __init__(self, log_repo: LogRepository) -> None:
        self._log_repo = log_repo

    async def list_logs(self, query: LogRetrievalQuery) -> LogPageResponse:
        filters = LogQueryFilters(
            page=query.page,
            size=query.size,
            sort=query.sort_value,
            service_name=query.service,
            level=query.level.value if query.level else None,
            from_time=query.from_,
            to_time=query.to,
        )

        if filters.page < 1:
            raise AppValidationError("Page must be >= 1", details={"field": "page"})
        if filters.size < 1:
            raise AppValidationError("Size must be >= 1", details={"field": "size"})

        result = await self._log_repo.fetch_page(filters)

        items = [
            LogEventListItem(
                id=log.id,
                service_id=log.service_health_id,
                service=result.service_names.get(log.service_health_id, "unknown"),
                timestamp=log.event_timestamp,
                level=log.level,
                message=log.message,
                trace_id=log.trace_id,
                attributes=log.attributes,
                source=log.source,
                ingested_at=log.ingested_at,
            )
            for log in result.items
        ]

        logger.info(
            "logs_retrieved",
            page=result.page,
            size=result.size,
            total=result.total,
            returned=len(items),
            service=query.service,
            level=query.level.value if query.level else None,
            sort=query.sort_value,
        )

        return LogPageResponse.from_result(
            items=items,
            page=result.page,
            size=result.size,
            total=result.total,
            sort=query.sort_value,
        )

    @staticmethod
    def calculate_offset(page: int, size: int) -> int:
        return (page - 1) * size

    @staticmethod
    def calculate_pages(total: int, size: int) -> int:
        if total == 0:
            return 0
        return math.ceil(total / size)
