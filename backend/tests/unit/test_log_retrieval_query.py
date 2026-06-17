"""Unit tests for log retrieval query validation."""

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from app.domain.enums import SortOrder
from app.schemas.log_retrieval import LogRetrievalQuery


class TestLogRetrievalQuery:
    def test_accepts_minimal_query(self):
        query = LogRetrievalQuery()
        assert query.page == 1
        assert query.size == 50
        assert query.sort == SortOrder.DESC

    def test_accepts_full_filter_set(self):
        start = datetime(2026, 6, 17, 0, 0, tzinfo=UTC)
        end = datetime(2026, 6, 17, 23, 59, tzinfo=UTC)
        query = LogRetrievalQuery(
            service="auth-service",
            level="ERROR",
            **{"from": start},
            to=end,
            page=2,
            size=25,
            sort="asc",
        )
        assert query.service == "auth-service"
        assert query.level.value == "ERROR"
        assert query.page == 2
        assert query.size == 25
        assert query.sort_value == "asc"

    def test_rejects_invalid_date_range(self):
        start = datetime(2026, 6, 18, tzinfo=UTC)
        end = datetime(2026, 6, 17, tzinfo=UTC)
        with pytest.raises(ValidationError, match="earlier than or equal"):
            LogRetrievalQuery(**{"from": start}, to=end)

    def test_rejects_page_size_over_limit(self):
        with pytest.raises(ValidationError):
            LogRetrievalQuery(size=201)

    def test_normalizes_service_name(self):
        query = LogRetrievalQuery(service="  auth-service  ")
        assert query.service == "auth-service"
