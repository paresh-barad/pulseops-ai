"""Unit tests for LogRetrievalService."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest

from app.domain.value_objects import LogPageResult, LogQueryFilters
from app.models.log import Log
from app.schemas.log_retrieval import LogRetrievalQuery
from app.services.log_retrieval_service import LogRetrievalService


def _log(service_id: UUID, message: str = "database timeout") -> Log:
    return Log(
        id=uuid4(),
        service_health_id=service_id,
        event_timestamp=datetime(2026, 6, 17, 10, 0, tzinfo=UTC),
        level="ERROR",
        message=message,
        trace_id=None,
        attributes={},
        source="backend",
        ingested_at=datetime(2026, 6, 17, 10, 0, 1, tzinfo=UTC),
    )


@pytest.fixture
def mock_log_repo():
    return AsyncMock(spec=["fetch_page"])


@pytest.fixture
def retrieval_service(mock_log_repo):
    return LogRetrievalService(mock_log_repo)


class TestLogRetrievalService:
    @pytest.mark.asyncio
    async def test_list_logs_returns_paginated_response(
        self, retrieval_service, mock_log_repo
    ):
        service_id = uuid4()
        log = _log(service_id)
        mock_log_repo.fetch_page.return_value = LogPageResult(
            items=[log],
            service_names={service_id: "auth-service"},
            total=1,
            page=1,
            size=50,
        )

        query = LogRetrievalQuery(service="auth-service", level="ERROR", sort="desc")
        response = await retrieval_service.list_logs(query)

        mock_log_repo.fetch_page.assert_awaited_once()
        filters: LogQueryFilters = mock_log_repo.fetch_page.await_args.args[0]
        assert filters.service_name == "auth-service"
        assert filters.level == "ERROR"
        assert filters.sort == "desc"

        assert response.total == 1
        assert response.page == 1
        assert response.size == 50
        assert response.pages == 1
        assert response.sort == "desc"
        assert len(response.items) == 1
        assert response.items[0].service == "auth-service"
        assert response.items[0].message == "database timeout"

    @pytest.mark.asyncio
    async def test_list_logs_empty_result(self, retrieval_service, mock_log_repo):
        mock_log_repo.fetch_page.return_value = LogPageResult(
            items=[],
            service_names={},
            total=0,
            page=1,
            size=50,
        )

        response = await retrieval_service.list_logs(LogRetrievalQuery(service="missing"))

        assert response.total == 0
        assert response.pages == 0
        assert response.items == []

    def test_calculate_offset(self):
        assert LogRetrievalService.calculate_offset(1, 50) == 0
        assert LogRetrievalService.calculate_offset(3, 25) == 50

    def test_calculate_pages(self):
        assert LogRetrievalService.calculate_pages(0, 50) == 0
        assert LogRetrievalService.calculate_pages(1, 50) == 1
        assert LogRetrievalService.calculate_pages(51, 50) == 2
