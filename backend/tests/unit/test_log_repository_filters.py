"""Unit tests for log repository filter building."""

from datetime import UTC, datetime
from uuid import uuid4

from app.domain.value_objects import LogQueryFilters
from app.models.log import Log
from app.repositories.log_repository import LogRepository


class TestLogRepositoryFilters:
    def test_build_filter_conditions_with_service_and_level(self):
        service_id = uuid4()
        filters = LogQueryFilters(
            service_name="auth-service",
            level="ERROR",
            from_time=datetime(2026, 6, 17, tzinfo=UTC),
            to_time=datetime(2026, 6, 18, tzinfo=UTC),
        )

        conditions = LogRepository._build_filter_conditions(filters, service_id)

        assert len(conditions) == 5
        assert Log.is_deleted.is_(False) in conditions

    def test_build_filter_conditions_without_service(self):
        filters = LogQueryFilters(level="INFO")
        conditions = LogRepository._build_filter_conditions(filters, None)
        assert len(conditions) == 2
