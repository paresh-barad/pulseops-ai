"""AI analysis API schemas."""

from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AIAnalyzeRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "incident_id": "00000000-0000-0000-0000-000000000001",
                },
                {
                    "service": "auth-service",
                    "title": "Error spike on auth-service",
                    "severity": "high",
                    "detection_type": "anomaly_composite",
                    "detection_context": {"score": 91, "triggered_detectors": ["error_spike"]},
                },
            ]
        }
    )

    incident_id: UUID | None = None
    service: str | None = None
    title: str | None = None
    severity: str | None = None
    detection_type: str = "anomaly_composite"
    detection_context: dict = Field(default_factory=dict)


class AIAnalyzeResponse(BaseModel):
    summary: str
    root_cause: str
    severity: str
    remediation: list[str]
    model_used: str
    tokens_used: int | None = None
    incident_id: UUID | None = None
