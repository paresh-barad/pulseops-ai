"""Integration tests for metrics API."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import create_app


@pytest.fixture
def app():
    return create_app()


@pytest.fixture
async def client(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_metrics_openapi_documents_endpoints(client):
    response = await client.get("/openapi.json")
    assert response.status_code == 200

    paths = response.json()["paths"]
    assert "/api/v1/metrics" in paths
    assert "/api/v1/metrics/trends" in paths

    metrics_get = paths["/api/v1/metrics"]["get"]
    param_names = {param["name"] for param in metrics_get["parameters"]}
    assert "service" in param_names
    assert "window_minutes" in param_names
