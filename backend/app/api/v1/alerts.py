"""Alert API routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.core.deps import get_alert_service, verify_api_key
from app.schemas.alerts import AlertListResponse, AlertTestRequest, AlertWorkflowResponse
from app.services.alert_service import AlertService

router = APIRouter(prefix="/alerts", tags=["Alerts"])


@router.get("", response_model=AlertListResponse, summary="List alerts")
async def list_alerts(
    status_filter: Annotated[str | None, Query(alias="status")] = None,
    service: Annotated[str | None, Query(description="Filter by service name")] = None,
    cursor: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    alert_service: AlertService = Depends(get_alert_service),
) -> AlertListResponse:
    return await alert_service.list_alerts(
        status=status_filter,
        service_name=service,
        limit=limit,
        cursor=cursor,
    )


@router.post(
    "/test",
    response_model=AlertWorkflowResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Test full alert workflow",
    description=(
        "Runs the escalation pipeline: create alert, simulated webhook, incident, "
        "and AI analysis. Use force=true to bypass score threshold."
    ),
    dependencies=[Depends(verify_api_key)],
)
async def test_alert_workflow(
    body: AlertTestRequest,
    alert_service: AlertService = Depends(get_alert_service),
) -> AlertWorkflowResponse:
    return await alert_service.test_workflow(body)
