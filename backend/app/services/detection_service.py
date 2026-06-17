"""Anomaly detection service."""

from datetime import timedelta
from uuid import UUID

from app.core.config import Settings
from app.core.logging import get_logger
from app.domain.detection import evaluate_error_spike, evaluate_volume_anomaly
from app.models.incident import Incident
from app.repositories.incident_repository import IncidentRepository
from app.repositories.log_repository import LogRepository
from app.utils.datetime import utc_now

logger = get_logger(__name__)


class DetectionService:
    def __init__(
        self,
        log_repo: LogRepository,
        incident_repo: IncidentRepository,
        settings: Settings,
    ) -> None:
        self._log_repo = log_repo
        self._incident_repo = incident_repo
        self._settings = settings

    async def evaluate_service(self, service_id: UUID) -> list[Incident]:
        """Evaluate detection rules for a service. Returns created incidents."""
        now = utc_now()
        window_minutes = 5
        since = now - timedelta(minutes=window_minutes)
        baseline_since = now - timedelta(minutes=60)

        current = await self._log_repo.aggregate_window(service_id, window_minutes, since, now)
        baseline = await self._log_repo.aggregate_window(
            service_id, 60, baseline_since, since
        )

        baseline_rate = baseline.error_rate
        baseline_stddev = baseline_rate * 0.5  # Simplified stddev estimate for MVP

        incidents: list[Incident] = []

        spike_result = evaluate_error_spike(
            current,
            baseline_rate,
            baseline_stddev,
            multiplier=self._settings.detection_error_multiplier,
            min_error_count=self._settings.detection_min_error_count,
        )

        if spike_result.triggered:
            incident = await self._create_incident(service_id, spike_result)
            incidents.append(incident)

        volume_result = evaluate_volume_anomaly(
            current,
            expected_count=max(baseline.total_count / 12, 1),  # 60min → 5min estimate
            volume_multiplier=self._settings.detection_volume_multiplier,
        )

        if volume_result.triggered:
            incident = await self._create_incident(service_id, volume_result)
            incidents.append(incident)

        return incidents

    async def _create_incident(self, service_id: UUID, result) -> Incident:
        incident = Incident(
            service_health_id=service_id,
            title=result.title,
            severity=result.severity,
            status="open",
            detection_type=result.detection_type,
            detection_context=result.context,
            detected_at=utc_now(),
        )
        created = await self._incident_repo.create(incident)
        logger.info(
            "incident_created",
            incident_id=str(created.id),
            detection_type=result.detection_type,
        )
        return created
