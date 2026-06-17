"""Dependency injection providers for FastAPI."""

from collections.abc import AsyncGenerator

from fastapi import Depends, Header, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.infrastructure.ai.anomaly_engine import AnomalyAIEngine, NoOpAnomalyAIEngine, OpenAIAnomalyAIEngine
from app.infrastructure.cache import MetricsCache, get_metrics_cache
from app.infrastructure.database import get_async_session
from app.repositories.alert_repository import AlertRepository
from app.repositories.incident_repository import IncidentRepository
from app.repositories.log_repository import LogRepository
from app.repositories.metrics_repository import MetricsRepository
from app.repositories.webhook_repository import WebhookRepository
from app.services.alert_service import AlertService
from app.services.anomaly_service import AnomalyService
from app.services.analysis_service import AnalysisService
from app.services.detection_service import DetectionService
from app.services.health_metrics_service import HealthMetricsService
from app.services.incident_service import IncidentService
from app.services.log_ingestion_service import LogIngestionService
from app.services.log_retrieval_service import LogRetrievalService
from app.services.metrics_service import MetricsService
from app.services.webhook_service import WebhookService


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    async for session in get_async_session():
        yield session


def get_log_repository(
    session: AsyncSession = Depends(get_db_session),
) -> LogRepository:
    return LogRepository(session)


def get_alert_repository(
    session: AsyncSession = Depends(get_db_session),
) -> AlertRepository:
    return AlertRepository(session)


def get_incident_repository(
    session: AsyncSession = Depends(get_db_session),
) -> IncidentRepository:
    return IncidentRepository(session)


def get_webhook_repository(
    session: AsyncSession = Depends(get_db_session),
) -> WebhookRepository:
    return WebhookRepository(session)


def get_metrics_repository(
    session: AsyncSession = Depends(get_db_session),
) -> MetricsRepository:
    return MetricsRepository(session)


def get_log_retrieval_service(
    log_repo: LogRepository = Depends(get_log_repository),
) -> LogRetrievalService:
    return LogRetrievalService(log_repo)


def get_metrics_cache_dep() -> MetricsCache:
    return get_metrics_cache()


def get_metrics_service(
    metrics_repo: MetricsRepository = Depends(get_metrics_repository),
    settings: Settings = Depends(get_settings),
    cache: MetricsCache = Depends(get_metrics_cache_dep),
) -> MetricsService:
    return MetricsService(metrics_repo, cache, settings)


def get_anomaly_ai_engine(settings: Settings = Depends(get_settings)) -> AnomalyAIEngine:
    if settings.ai_enabled and settings.ai_provider_base_url:
        return OpenAIAnomalyAIEngine(enabled=True)
    return NoOpAnomalyAIEngine()


def get_anomaly_service(
    metrics_repo: MetricsRepository = Depends(get_metrics_repository),
    settings: Settings = Depends(get_settings),
    ai_engine: AnomalyAIEngine = Depends(get_anomaly_ai_engine),
) -> AnomalyService:
    return AnomalyService.create_default(metrics_repo, settings, ai_engine=ai_engine)


def get_detection_service(
    log_repo: LogRepository = Depends(get_log_repository),
    incident_repo: IncidentRepository = Depends(get_incident_repository),
    settings: Settings = Depends(get_settings),
) -> DetectionService:
    return DetectionService(log_repo, incident_repo, settings)


def get_incident_service(
    incident_repo: IncidentRepository = Depends(get_incident_repository),
    log_repo: LogRepository = Depends(get_log_repository),
) -> IncidentService:
    return IncidentService(incident_repo, log_repo)


def get_analysis_service(
    incident_repo: IncidentRepository = Depends(get_incident_repository),
    log_repo: LogRepository = Depends(get_log_repository),
    settings: Settings = Depends(get_settings),
) -> AnalysisService:
    return AnalysisService(incident_repo, log_repo, settings)


def get_webhook_service(
    webhook_repo: WebhookRepository = Depends(get_webhook_repository),
    incident_repo: IncidentRepository = Depends(get_incident_repository),
    alert_repo: AlertRepository = Depends(get_alert_repository),
    settings: Settings = Depends(get_settings),
) -> WebhookService:
    return WebhookService(webhook_repo, incident_repo, settings, alert_repo=alert_repo)


def get_alert_service(
    alert_repo: AlertRepository = Depends(get_alert_repository),
    incident_repo: IncidentRepository = Depends(get_incident_repository),
    metrics_repo: MetricsRepository = Depends(get_metrics_repository),
    anomaly_service: AnomalyService = Depends(get_anomaly_service),
    analysis_service: AnalysisService = Depends(get_analysis_service),
    webhook_service: WebhookService = Depends(get_webhook_service),
    settings: Settings = Depends(get_settings),
) -> AlertService:
    return AlertService(
        alert_repo,
        incident_repo,
        metrics_repo,
        anomaly_service,
        analysis_service,
        webhook_service,
        settings,
    )


def get_log_ingestion_service(
    log_repo: LogRepository = Depends(get_log_repository),
    alert_service: AlertService = Depends(get_alert_service),
    settings: Settings = Depends(get_settings),
) -> LogIngestionService:
    workflow = alert_service if settings.workflow_auto_trigger else None
    return LogIngestionService(log_repo, alert_service=workflow)


def get_health_metrics_service(
    metrics_repo: MetricsRepository = Depends(get_metrics_repository),
    log_repo: LogRepository = Depends(get_log_repository),
) -> HealthMetricsService:
    return HealthMetricsService(metrics_repo, log_repo)


async def verify_api_key(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    settings: Settings = Depends(get_settings),
) -> None:
    """Optional API key authentication for single-tenant MVP."""
    if settings.api_key and x_api_key != settings.api_key:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
