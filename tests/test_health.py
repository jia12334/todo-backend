"""
Health check endpoint tests.
"""

import pytest
from httpx import AsyncClient, ASGITransport

from app.main import app


@pytest.fixture
async def health_client() -> AsyncClient:
    """HTTP client for health checks (no auth needed)."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        yield client


class TestHealthEndpoint:
    """Tests for health check endpoint."""

    async def test_health_returns_200(self, health_client: AsyncClient):
        """T041: Verify health endpoint returns 200."""
        response = await health_client.get("/health")
        assert response.status_code == 200

    async def test_health_returns_status(self, health_client: AsyncClient):
        """Verify health endpoint returns status field."""
        response = await health_client.get("/health")
        data = response.json()
        assert "status" in data
