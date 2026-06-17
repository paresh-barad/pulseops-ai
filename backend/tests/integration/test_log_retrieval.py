"""Integration tests for log retrieval API."""

from datetime import UTC, datetime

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
async def test_list_logs_invalid_date_range_returns_422(client):
    response = await client.get(
        "/api/v1/logs",
        params={
            "from": datetime(2026, 6, 18, tzinfo=UTC).isoformat(),
            "to": datetime(2026, 6, 17, tzinfo=UTC).isoformat(),
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_list_logs_openapi_documents_query_params(client):
    response = await client.get("/openapi.json")
    assert response.status_code == 200

    get_logs = response.json()["paths"]["/api/v1/logs"]["get"]
    param_names = {param["name"] for param in get_logs["parameters"]}
    assert {"service", "level", "from", "to", "page", "size", "sort"}.issubset(param_names)
