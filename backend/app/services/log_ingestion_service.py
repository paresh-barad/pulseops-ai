"""Log ingestion service."""

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ValidationError as AppValidationError
from app.core.logging import get_logger
from app.domain.enums import LogLevel
from app.domain.validation import LogValidationError
from app.repositories.log_repository import LogRepository, LogRepositoryError
from app.repositories.service_repository import ServiceRepository
from app.schemas.logs import LogIngestBatchResponse, LogIngestRequest, LogIngestResponse

logger = get_logger(__name__)

MAX_BATCH_SIZE = 500
_WORKFLOW_LEVELS = {LogLevel.ERROR, LogLevel.FATAL}


class LogIngestionService:
    def __init__(
        self,
        log_repo: LogRepository,
        alert_service=None,
        session: AsyncSession | None = None,
    ) -> None:
        self._log_repo = log_repo
        self._session = session or log_repo._session
        self._service_repo = ServiceRepository(self._session)
        self._alert_service = alert_service

    @property
    def log_repo(self) -> LogRepository:
        return self._log_repo

    async def ingest(self, payload: LogIngestRequest) -> LogIngestResponse:
        """Ingest a single log event with validation, persistence, and audit logging."""
        try:
            service = await self._service_repo.upsert_by_name(payload.service)
            log = await self._log_repo.create_one(service.id, payload)
            await self._service_repo.record_log_activity(
                service.id,
                event_timestamp=log.event_timestamp,
                level=log.level,
            )

            logger.info(
                "log_ingested",
                log_id=str(log.id),
                service=payload.service,
                level=log.level,
                source=payload.source,
                trace_id=payload.trace_id,
            )

            await self._maybe_trigger_workflow(payload.service, payload.level)

            return LogIngestResponse(
                id=log.id,
                service=payload.service,
                level=log.level,
                ingested_at=log.ingested_at,
                status="accepted",
            )
        except LogValidationError as exc:
            logger.warning(
                "log_ingestion_validation_failed",
                service=payload.service,
                field=exc.field,
                error=str(exc),
            )
            raise AppValidationError(str(exc), details={"field": exc.field}) from exc
        except LogRepositoryError:
            logger.exception(
                "log_ingestion_persistence_failed",
                service=payload.service,
                level=payload.level.value,
            )
            raise
        except SQLAlchemyError as exc:
            logger.exception("log_ingestion_database_error", service=payload.service)
            raise LogRepositoryError("Database error during log ingestion") from exc

    async def ingest_batch(self, events: list[LogIngestRequest]) -> LogIngestBatchResponse:
        if not events:
            raise AppValidationError("At least one event is required")
        if len(events) > MAX_BATCH_SIZE:
            raise AppValidationError(
                f"Batch size exceeds maximum of {MAX_BATCH_SIZE}",
                details={"max_batch_size": MAX_BATCH_SIZE, "received": len(events)},
            )

        try:
            service_names = {event.service for event in events}
            service_map = {
                name: await self._service_repo.upsert_by_name(name) for name in service_names
            }

            all_logs = []
            for name in service_names:
                service_events = [event for event in events if event.service == name]
                service = service_map[name]
                logs = await self._log_repo.create_many(service.id, service_events)
                all_logs.extend(logs)

                for log in logs:
                    await self._service_repo.record_log_activity(
                        service.id,
                        event_timestamp=log.event_timestamp,
                        level=log.level,
                    )

            logger.info(
                "logs_ingested_batch",
                count=len(all_logs),
                services=sorted(service_names),
            )

            for name in service_names:
                service_events = [event for event in events if event.service == name]
                if any(event.level in _WORKFLOW_LEVELS for event in service_events):
                    await self._maybe_trigger_workflow(name, LogLevel.ERROR)

            return LogIngestBatchResponse(
                ingested_count=len(all_logs),
                log_ids=[log.id for log in all_logs],
                status="accepted",
            )
        except LogValidationError as exc:
            raise AppValidationError(str(exc), details={"field": exc.field}) from exc
        except LogRepositoryError:
            logger.exception("log_batch_ingestion_persistence_failed", count=len(events))
            raise
        except SQLAlchemyError as exc:
            logger.exception("log_batch_ingestion_database_error", count=len(events))
            raise LogRepositoryError("Database error during batch log ingestion") from exc

    # Backward-compatible aliases
    async def ingest_one(self, event: LogIngestRequest) -> LogIngestResponse:
        return await self.ingest(event)

    async def _maybe_trigger_workflow(self, service_name: str, level: LogLevel) -> None:
        if not self._alert_service or level not in _WORKFLOW_LEVELS:
            return
        try:
            await self._alert_service.process_service(service_name)
        except Exception:
            logger.exception("alert_workflow_trigger_failed", service=service_name)
