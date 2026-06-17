"""Unit tests for LogIngestionService."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from app.core.exceptions import ValidationError as AppValidationError
from app.models.log import Log
from app.models.service_health import ServiceHealth
from app.repositories.log_repository import LogRepositoryError
from app.schemas.logs import LogIngestRequest
from app.services.log_ingestion_service import LogIngestionService


def _payload(**overrides) -> LogIngestRequest:
    defaults = {
        "service": "auth-service",
        "level": "ERROR",
        "message": "database timeout",
        "source": "backend",
        "metadata": {},
    }
    defaults.update(overrides)
    return LogIngestRequest(**defaults)


def _service(name: str = "auth-service") -> ServiceHealth:
    service = ServiceHealth(service_name=name, environment="production", metadata_={})
    service.id = uuid4()
    return service


def _log(service_id, payload: LogIngestRequest) -> Log:
    ingested_at = datetime.now(UTC)
    return Log(
        id=uuid4(),
        service_health_id=service_id,
        event_timestamp=payload.event_timestamp,
        level=payload.level.value,
        message=payload.message,
        trace_id=payload.trace_id,
        attributes=payload.metadata,
        source=payload.source,
        ingested_at=ingested_at,
    )


@pytest.fixture
def mock_log_repo():
    return AsyncMock(spec=["create_one", "create_many"])


@pytest.fixture
def mock_session():
    return MagicMock()


@pytest.fixture
def ingestion_service(mock_log_repo, mock_session):
    return LogIngestionService(mock_log_repo, session=mock_session)


class TestLogIngestionService:
    @pytest.mark.asyncio
    async def test_ingest_persists_log_and_returns_response(
        self, ingestion_service, mock_log_repo, monkeypatch
    ):
        payload = _payload()
        service = _service()
        persisted = _log(service.id, payload)

        mock_service_repo = AsyncMock()
        mock_service_repo.upsert_by_name.return_value = service
        mock_service_repo.record_log_activity = AsyncMock()
        mock_log_repo.create_one.return_value = persisted

        monkeypatch.setattr(
            "app.services.log_ingestion_service.ServiceRepository",
            lambda _session: mock_service_repo,
        )

        result = await ingestion_service.ingest(payload)

        mock_service_repo.upsert_by_name.assert_awaited_once_with("auth-service")
        mock_log_repo.create_one.assert_awaited_once_with(service.id, payload)
        mock_service_repo.record_log_activity.assert_awaited_once()
        assert result.id == persisted.id
        assert result.service == "auth-service"
        assert result.level == "ERROR"
        assert result.status == "accepted"

    @pytest.mark.asyncio
    async def test_ingest_batch_enforces_max_size(self, ingestion_service):
        events = [_payload(message=f"error {index}") for index in range(501)]

        with pytest.raises(AppValidationError, match="Batch size exceeds"):
            await ingestion_service.ingest_batch(events)

    @pytest.mark.asyncio
    async def test_ingest_batch_rejects_empty_list(self, ingestion_service):
        with pytest.raises(AppValidationError, match="At least one event"):
            await ingestion_service.ingest_batch([])

    @pytest.mark.asyncio
    async def test_ingest_propagates_repository_errors(
        self, ingestion_service, mock_log_repo, monkeypatch
    ):
        payload = _payload()
        service = _service()

        mock_service_repo = AsyncMock()
        mock_service_repo.upsert_by_name.return_value = service
        mock_log_repo.create_one.side_effect = LogRepositoryError("db down")

        monkeypatch.setattr(
            "app.services.log_ingestion_service.ServiceRepository",
            lambda _session: mock_service_repo,
        )

        with pytest.raises(LogRepositoryError, match="db down"):
            await ingestion_service.ingest(payload)

    @pytest.mark.asyncio
    async def test_ingest_batch_returns_log_ids(
        self, ingestion_service, mock_log_repo, monkeypatch
    ):
        payload = _payload()
        service = _service()
        persisted = _log(service.id, payload)

        mock_service_repo = AsyncMock()
        mock_service_repo.upsert_by_name.return_value = service
        mock_service_repo.record_log_activity = AsyncMock()
        mock_log_repo.create_many.return_value = [persisted]

        monkeypatch.setattr(
            "app.services.log_ingestion_service.ServiceRepository",
            lambda _session: mock_service_repo,
        )

        result = await ingestion_service.ingest_batch([payload])

        assert result.ingested_count == 1
        assert result.log_ids == [persisted.id]
        assert result.status == "accepted"
