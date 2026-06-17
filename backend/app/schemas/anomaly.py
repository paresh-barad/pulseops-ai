"""Anomaly detection API schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.domain.detection.base import HistoricalLogBucket


class HistoricalLogBucketInput(BaseModel):
    timestamp: datetime
    total_count: int = Field(..., ge=0)
    error_count: int = Field(..., ge=0)
    warn_count: int = Field(default=0, ge=0)

    @field_validator("error_count")
    @classmethod
    def validate_error_count(cls, value: int, info) -> int:
        total = info.data.get("total_count", 0)
        if value > total:
            raise ValueError("error_count cannot exceed total_count")
        return value

    def to_domain(self) -> HistoricalLogBucket:
        return HistoricalLogBucket(
            timestamp=self.timestamp,
            total_count=self.total_count,
            error_count=self.error_count,
            warn_count=self.warn_count,
        )


class AnomalyDetectRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "service": "auth-service",
                    "buckets": [
                        {
                            "timestamp": "2026-06-17T10:00:00Z",
                            "total_count": 100,
                            "error_count": 2,
                            "warn_count": 1,
                        },
                        {
                            "timestamp": "2026-06-17T10:05:00Z",
                            "total_count": 120,
                            "error_count": 45,
                            "warn_count": 3,
                        },
                    ],
                }
            ]
        }
    )

    service: str | None = Field(default=None, examples=["auth-service"])
    buckets: list[HistoricalLogBucketInput] = Field(..., min_length=2)


class DetectorResultResponse(BaseModel):
    detector: str
    anomaly: bool
    severity: str
    score: float
    context: dict


class AnomalyDetectResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "anomaly": True,
                    "severity": "HIGH",
                    "score": 91.0,
                    "method": "composite",
                    "service": "auth-service",
                    "detectors": [],
                }
            ]
        }
    )

    anomaly: bool
    severity: str = Field(examples=["HIGH"])
    score: float = Field(..., ge=0, le=100, examples=[91.0])
    method: str = "composite"
    service: str | None = None
    detectors: list[DetectorResultResponse] = Field(default_factory=list)
