"""Integration tests for log ingestion API."""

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
async def test_ingest_log_validation_error_returns_422(client):
    response = await client.post(
        "/api/v1/logs",
        json={
            "service": "auth-service",
            "level": "NOT_A_LEVEL",
            "message": "database timeout",
            "source": "backend",
            "metadata": {},
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_ingest_log_openapi_schema_contains_example(client):
    response = await client.get("/openapi.json")
    assert response.status_code == 200

    schema = response.json()
    log_ingest_schema = schema["components"]["schemas"]["LogIngestRequest"]
    schema_text = str(log_ingest_schema)
    assert "auth-service" in schema_text
    assert "database timeout" in schema_text
