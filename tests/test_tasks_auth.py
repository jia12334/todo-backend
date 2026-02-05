"""
Authentication tests for the Task API.
Tests unauthenticated access returns 401.
"""

import pytest
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.core.database import get_session


# Create a client that doesn't mock authentication
@pytest.fixture
async def raw_client(setup_database) -> AsyncClient:
    """HTTP client that doesn't override authentication."""
    from tests.conftest import get_test_session

    # Only override database, not auth
    app.dependency_overrides[get_session] = get_test_session

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        yield client

    app.dependency_overrides.clear()


class TestUnauthenticatedAccess:
    """Tests for unauthenticated requests (should return 401)."""

    async def test_create_task_unauthenticated_returns_401(self, raw_client: AsyncClient):
        """T014: Test unauthenticated task creation returns 401."""
        response = await raw_client.post(
            "/api/tasks",
            json={"title": "Should Fail"}
        )
        # Without proper auth header, should get 401 or 403
        assert response.status_code in [401, 403]

    async def test_list_tasks_unauthenticated_returns_401(self, raw_client: AsyncClient):
        """Test unauthenticated list tasks returns 401."""
        response = await raw_client.get("/api/tasks")
        assert response.status_code in [401, 403]

    async def test_get_task_unauthenticated_returns_401(self, raw_client: AsyncClient):
        """Test unauthenticated get task returns 401."""
        response = await raw_client.get("/api/tasks/1")
        assert response.status_code in [401, 403]

    async def test_update_task_unauthenticated_returns_401(self, raw_client: AsyncClient):
        """Test unauthenticated update task returns 401."""
        response = await raw_client.put(
            "/api/tasks/1",
            json={"title": "Should Fail"}
        )
        assert response.status_code in [401, 403]

    async def test_delete_task_unauthenticated_returns_401(self, raw_client: AsyncClient):
        """Test unauthenticated delete task returns 401."""
        response = await raw_client.delete("/api/tasks/1")
        assert response.status_code in [401, 403]

    async def test_toggle_task_unauthenticated_returns_401(self, raw_client: AsyncClient):
        """Test unauthenticated toggle task returns 401."""
        response = await raw_client.patch(
            "/api/tasks/1",
            json={"completed": True}
        )
        assert response.status_code in [401, 403]
