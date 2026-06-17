"""Domain enumerations."""

from enum import StrEnum


class LogLevel(StrEnum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARN = "WARN"
    ERROR = "ERROR"
    FATAL = "FATAL"


class SortOrder(StrEnum):
    ASC = "asc"
    DESC = "desc"


class IncidentSeverity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IncidentStatus(StrEnum):
    OPEN = "open"
    INVESTIGATING = "investigating"
    RESOLVED = "resolved"


class DetectionType(StrEnum):
    ERROR_SPIKE = "error_spike"
    VOLUME_ANOMALY = "volume_anomaly"
    PATTERN_MATCH = "pattern_match"


class WebhookDeliveryStatus(StrEnum):
    PENDING = "pending"
    SIMULATED = "simulated"
    DELIVERED = "delivered"
    FAILED = "failed"


class Environment(StrEnum):
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
