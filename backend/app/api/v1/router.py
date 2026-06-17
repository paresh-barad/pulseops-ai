"""API v1 router aggregation."""

from fastapi import APIRouter

from app.api.v1 import ai, alerts, anomalies, health, incidents, logs, metrics, services, webhooks

api_v1_router = APIRouter(prefix="/api/v1")

api_v1_router.include_router(logs.router)
api_v1_router.include_router(incidents.router)
api_v1_router.include_router(alerts.router)
api_v1_router.include_router(ai.router)
api_v1_router.include_router(webhooks.router)
api_v1_router.include_router(metrics.router)
api_v1_router.include_router(anomalies.router)
api_v1_router.include_router(services.router)

# Health routes live at root level (not under /api/v1)
health_router = health.router
