"""Background detection worker (Phase 2+).

MVP uses synchronous detection triggered post-ingest.
This module is a placeholder for async job processing with Redis/ARQ.
"""

from uuid import UUID

from app.core.logging import get_logger

logger = get_logger(__name__)


async def enqueue_detection(service_id: UUID) -> None:
    """Placeholder: enqueue detection job for async processing."""
    logger.debug("detection_job_enqueued", service_id=str(service_id))


async def process_detection_job(service_id: UUID) -> None:
    """Placeholder: process detection job from queue."""
    logger.debug("detection_job_processed", service_id=str(service_id))
