"""
User isolation tests for the Task API.
Tests that users cannot access each other's tasks.

Note: These tests verify user isolation by creating tasks directly in the database
for different users and then testing access through a single authenticated client.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import Task


class TestUserIsolation:
    """Tests for cross-user task isolation."""

    async def test_user_cannot_see_other_user_tasks(
        self,
        client_user_a: AsyncClient,
        test_session: AsyncSession
    ):
        """T018: Test cross-user isolation (User A cannot see User B's tasks)."""
        # Create a task directly in DB for User B
        user_b_task = Task(
            title="User B's Private Task",
            user_id="user-b-id",
        )
        test_session.add(user_b_task)
        await test_session.commit()
        await test_session.refresh(user_b_task)
        user_b_task_id = user_b_task.id

        # Create a task for User A via API
        create_response = await client_user_a.post(
            "/api/tasks",
            json={"title": "User A's Task"}
        )
        user_a_task_id = create_response.json()["id"]

        # User A lists tasks - should only see their own task
        list_response = await client_user_a.get("/api/tasks")
        assert list_response.status_code == 200
        user_a_tasks = list_response.json()

        # Verify User B's task is NOT in User A's list
        task_ids = [t["id"] for t in user_a_tasks]
        assert user_b_task_id not in task_ids

        # Verify all visible tasks belong to User A
        for task in user_a_tasks:
            assert task["user_id"] == "user-a-id"

    async def test_update_other_user_task_returns_404(
        self,
        client_user_a: AsyncClient,
        test_session: AsyncSession
    ):
        """T024: Test update another user's task returns 404."""
        # Create a task directly in DB for User B
        user_b_task = Task(
            title="User B's Task",
            user_id="user-b-id",
        )
        test_session.add(user_b_task)
        await test_session.commit()
        await test_session.refresh(user_b_task)
        user_b_task_id = user_b_task.id

        # User A tries to update User B's task
        update_response = await client_user_a.put(
            f"/api/tasks/{user_b_task_id}",
            json={"title": "Hacked Title"}
        )
        # Should return 404 (not 403) to avoid revealing task existence
        assert update_response.status_code == 404

    async def test_toggle_other_user_task_returns_404(
        self,
        client_user_a: AsyncClient,
        test_session: AsyncSession
    ):
        """T029: Test toggle another user's task returns 404."""
        # Create a task directly in DB for User B
        user_b_task = Task(
            title="User B's Task",
            user_id="user-b-id",
        )
        test_session.add(user_b_task)
        await test_session.commit()
        await test_session.refresh(user_b_task)
        user_b_task_id = user_b_task.id

        # User A tries to toggle User B's task
        toggle_response = await client_user_a.patch(
            f"/api/tasks/{user_b_task_id}",
            json={"completed": True}
        )
        assert toggle_response.status_code == 404

    async def test_delete_other_user_task_returns_404(
        self,
        client_user_a: AsyncClient,
        test_session: AsyncSession
    ):
        """T034: Test delete another user's task returns 404."""
        # Create a task directly in DB for User B
        user_b_task = Task(
            title="User B's Task",
            user_id="user-b-id",
        )
        test_session.add(user_b_task)
        await test_session.commit()
        await test_session.refresh(user_b_task)
        user_b_task_id = user_b_task.id

        # User A tries to delete User B's task
        delete_response = await client_user_a.delete(f"/api/tasks/{user_b_task_id}")
        assert delete_response.status_code == 404

        # Verify task still exists in DB
        await test_session.refresh(user_b_task)
        assert user_b_task.id == user_b_task_id

    async def test_get_other_user_task_returns_404(
        self,
        client_user_a: AsyncClient,
        test_session: AsyncSession
    ):
        """T038: Test get another user's task returns 404."""
        # Create a task directly in DB for User B
        user_b_task = Task(
            title="User B's Private Task",
            user_id="user-b-id",
        )
        test_session.add(user_b_task)
        await test_session.commit()
        await test_session.refresh(user_b_task)
        user_b_task_id = user_b_task.id

        # User A tries to get User B's task
        get_response = await client_user_a.get(f"/api/tasks/{user_b_task_id}")
        assert get_response.status_code == 404
