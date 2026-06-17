"""Log ingestion validation rules."""

import re
from typing import Any

from app.domain.enums import LogLevel

SERVICE_NAME_PATTERN = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,127}$")
MAX_MESSAGE_LENGTH = 65_536
MAX_METADATA_KEYS = 50
MAX_METADATA_VALUE_LENGTH = 4_096


class LogValidationError(ValueError):
    """Raised when log payload fails business validation."""

    def __init__(self, message: str, *, field: str | None = None) -> None:
        super().__init__(message)
        self.field = field


def normalize_service_name(service: str) -> str:
    normalized = service.strip()
    if not normalized:
        raise LogValidationError("Service name is required", field="service")
    if len(normalized) > 128:
        raise LogValidationError("Service name must be 128 characters or fewer", field="service")
    if not SERVICE_NAME_PATTERN.match(normalized):
        raise LogValidationError(
            "Service name must start with alphanumeric and contain only letters, "
            "numbers, dots, hyphens, or underscores",
            field="service",
        )
    return normalized


def normalize_log_level(level: str | LogLevel) -> str:
    raw = level.value if isinstance(level, LogLevel) else str(level)
    normalized = raw.strip().upper()
    try:
        return LogLevel(normalized).value
    except ValueError as exc:
        allowed = ", ".join(level.value for level in LogLevel)
        raise LogValidationError(
            f"Invalid log level '{raw}'. Allowed values: {allowed}",
            field="level",
        ) from exc


def validate_message(message: str) -> str:
    normalized = message.strip()
    if not normalized:
        raise LogValidationError("Message is required", field="message")
    if len(normalized) > MAX_MESSAGE_LENGTH:
        raise LogValidationError(
            f"Message must be {MAX_MESSAGE_LENGTH} characters or fewer",
            field="message",
        )
    return normalized


def validate_metadata(metadata: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(metadata, dict):
        raise LogValidationError("Metadata must be a JSON object", field="metadata")

    if len(metadata) > MAX_METADATA_KEYS:
        raise LogValidationError(
            f"Metadata cannot exceed {MAX_METADATA_KEYS} keys",
            field="metadata",
        )

    sanitized: dict[str, Any] = {}
    for key, value in metadata.items():
        if not isinstance(key, str) or not key.strip():
            raise LogValidationError("Metadata keys must be non-empty strings", field="metadata")
        if len(key) > 128:
            raise LogValidationError("Metadata keys must be 128 characters or fewer", field="metadata")

        if isinstance(value, str) and len(value) > MAX_METADATA_VALUE_LENGTH:
            raise LogValidationError(
                f"Metadata value for '{key}' exceeds {MAX_METADATA_VALUE_LENGTH} characters",
                field="metadata",
            )
        sanitized[key] = value

    return sanitized


def validate_source(source: str | None) -> str | None:
    if source is None:
        return None
    normalized = source.strip()
    if not normalized:
        return None
    if len(normalized) > 256:
        raise LogValidationError("Source must be 256 characters or fewer", field="source")
    return normalized
