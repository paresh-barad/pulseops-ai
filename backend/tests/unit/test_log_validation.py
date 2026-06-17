"""Unit tests for log validation rules."""

import pytest
from pydantic import ValidationError as PydanticValidationError

from app.domain.validation import (
    LogValidationError,
    normalize_log_level,
    normalize_service_name,
    validate_message,
    validate_metadata,
)
from app.schemas.logs import LogIngestRequest


class TestNormalizeServiceName:
    def test_accepts_valid_service_name(self):
        assert normalize_service_name("auth-service") == "auth-service"

    def test_strips_whitespace(self):
        assert normalize_service_name("  payment-api  ") == "payment-api"

    def test_rejects_empty_service(self):
        with pytest.raises(LogValidationError, match="required"):
            normalize_service_name("   ")

    def test_rejects_invalid_characters(self):
        with pytest.raises(LogValidationError, match="alphanumeric"):
            normalize_service_name("bad service!")


class TestNormalizeLogLevel:
    def test_normalizes_case(self):
        assert normalize_log_level("error") == "ERROR"

    def test_rejects_invalid_level(self):
        with pytest.raises(LogValidationError, match="Invalid log level"):
            normalize_log_level("TRACE")


class TestValidateMessage:
    def test_rejects_blank_message(self):
        with pytest.raises(LogValidationError, match="required"):
            validate_message("   ")


class TestValidateMetadata:
    def test_rejects_too_many_keys(self):
        metadata = {f"key_{index}": "value" for index in range(51)}
        with pytest.raises(LogValidationError, match="cannot exceed"):
            validate_metadata(metadata)


class TestLogIngestRequestSchema:
    def test_accepts_valid_payload(self):
        payload = LogIngestRequest(
            service="auth-service",
            level="ERROR",
            message="database timeout",
            source="backend",
            metadata={},
        )
        assert payload.service == "auth-service"
        assert payload.level.value == "ERROR"
        assert payload.metadata == {}

    def test_rejects_missing_message(self):
        with pytest.raises(PydanticValidationError):
            LogIngestRequest(
                service="auth-service",
                level="ERROR",
                message="",
                source="backend",
                metadata={},
            )

    def test_rejects_invalid_level(self):
        with pytest.raises(PydanticValidationError):
            LogIngestRequest(
                service="auth-service",
                level="TRACE",
                message="database timeout",
                source="backend",
                metadata={},
            )

    def test_defaults_timestamp_when_omitted(self):
        payload = LogIngestRequest(
            service="auth-service",
            level="INFO",
            message="ok",
            metadata={},
        )
        assert payload.event_timestamp is not None
