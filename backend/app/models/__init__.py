"""SQLAlchemy ORM models package."""

from app.models.alert import Alert
from app.models.base import AuditMixin, SoftDeleteMixin, TimestampMixin
from app.models.incident import Incident
from app.models.log import Log
from app.models.service_health import ServiceHealth
from app.models.webhook_event import WebhookEvent

# Backward-compatible aliases for legacy imports (pre-v2 schema)
LogEvent = Log
Service = ServiceHealth
WebhookDelivery = WebhookEvent

__all__ = [
    "AuditMixin",
    "SoftDeleteMixin",
    "TimestampMixin",
    "ServiceHealth",
    "Service",
    "Log",
    "LogEvent",
    "Alert",
    "Incident",
    "WebhookEvent",
    "WebhookDelivery",
]
