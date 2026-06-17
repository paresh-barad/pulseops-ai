"""Log ingestion and retrieval API routes."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.core.deps import (
    get_log_ingestion_service,
    get_log_retrieval_service,
    verify_api_key,
)
from app.domain.enums import LogLevel, SortOrder
from app.schemas.log_retrieval import LogPageResponse, LogRetrievalQuery
from app.schemas.logs import (
    LogEventBatchCreate,
    LogIngestBatchResponse,
    LogIngestRequest,
    LogIngestResponse,
)
from app.services.log_ingestion_service import LogIngestionService
from app.services.log_retrieval_service import LogRetrievalService

router = APIRouter(prefix="/logs", tags=["Logs"])


@router.post(
    "",
    response_model=LogIngestResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Ingest a single log event",
    description=(
        "Accepts a structured log event, validates the payload, persists it asynchronously, "
        "and auto-registers the service in `service_health` if not already present."
    ),
    responses={
        202: {"description": "Log accepted and persisted"},
        422: {"description": "Validation error"},
        500: {"description": "Persistence error"},
    },
    dependencies=[Depends(verify_api_key)],
)
async def ingest_log(
    payload: LogIngestRequest,
    service: LogIngestionService = Depends(get_log_ingestion_service),
) -> LogIngestResponse:
    return await service.ingest(payload)


@router.post(
    "/batch",
    response_model=LogIngestBatchResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Ingest a batch of log events",
    dependencies=[Depends(verify_api_key)],
)
async def ingest_logs_batch(
    batch: LogEventBatchCreate,
    service: LogIngestionService = Depends(get_log_ingestion_service),
) -> LogIngestBatchResponse:
    return await service.ingest_batch(batch.events)


@router.get(
    "",
    response_model=LogPageResponse,
    summary="Retrieve log events",
    description=(
        "Returns a paginated list of log events. Supports filtering by service, log level, "
        "and event timestamp range. Results are sorted by `event_timestamp` in ascending or "
        "descending order."
    ),
    responses={
        200: {"description": "Paginated log events"},
        422: {"description": "Invalid query parameters"},
    },
)
async def list_logs(
    service: Annotated[str | None, Query(description="Filter by service name")] = None,
    level: Annotated[LogLevel | None, Query(description="Filter by log level")] = None,
    from_time: Annotated[
        datetime | None,
        Query(alias="from", description="Start of date range (inclusive, ISO 8601)"),
    ] = None,
    to_time: Annotated[
        datetime | None,
        Query(alias="to", description="End of date range (inclusive, ISO 8601)"),
    ] = None,
    page: Annotated[int, Query(ge=1, description="Page number (1-based)")] = 1,
    size: Annotated[int, Query(ge=1, le=200, description="Page size")] = 50,
    sort: Annotated[SortOrder, Query(description="Sort direction by event timestamp")] = SortOrder.DESC,
    retrieval_service: LogRetrievalService = Depends(get_log_retrieval_service),
) -> LogPageResponse:
    query = LogRetrievalQuery(
        service=service,
        level=level,
        **{"from": from_time},
        to=to_time,
        page=page,
        size=size,
        sort=sort,
    )
    return await retrieval_service.list_logs(query)
