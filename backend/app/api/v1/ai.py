"""AI analysis API routes."""

from fastapi import APIRouter, Depends, status

from app.core.deps import get_analysis_service, verify_api_key
from app.schemas.ai import AIAnalyzeRequest, AIAnalyzeResponse
from app.services.analysis_service import AnalysisService

router = APIRouter(prefix="/ai", tags=["AI"])


@router.post(
    "/analyze",
    response_model=AIAnalyzeResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate AI incident analysis",
    description=(
        "Analyze an existing incident by ID, or provide service context for ad-hoc analysis. "
        "Returns summary, root cause, severity, and remediation steps."
    ),
    dependencies=[Depends(verify_api_key)],
)
async def analyze(
    body: AIAnalyzeRequest,
    service: AnalysisService = Depends(get_analysis_service),
) -> AIAnalyzeResponse:
    return await service.analyze_request(body)
