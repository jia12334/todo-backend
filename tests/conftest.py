"""
Test fixtures and configuration for the backend test suite.
"""

import pytest
from typing import AsyncGenerator
from httpx import AsyncClient, ASGITransport
from sqlmodel import SQLModel
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from unittest.mock import AsyncMock, patch

from app.main import app
from app.core.database import get_session
from app.core.auth import get_current_user, CurrentUser


# Test database URL - in-memory SQLite for isolation
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

# Create test engine with StaticPool for in-memory SQLite
test_engine = create_async_engine(
    TEST_DATABASE_URL,
    echo=False,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

# Test session factory
TestAsyncSession = sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_test_session() -> AsyncGenerator[AsyncSession, None]:
    """Override database session for tests."""
    async with TestAsyncSession() as session:
        yield session


def create_mock_user(user_id: str = "test-user-1", email: str = "test@example.com") -> CurrentUser:
    """Create a mock authenticated user."""
    return CurrentUser(id=user_id, email=email)


@pytest.fixture
def mock_user_a() -> CurrentUser:
    """User A for testing."""
    return create_mock_user("user-a-id", "user-a@example.com")


@pytest.fixture
def mock_user_b() -> CurrentUser:
    """User B for testing (different user for isolation tests)."""
    return create_mock_user("user-b-id", "user-b@example.com")


@pytest.fixture
async def setup_database():
    """Create database tables before tests."""
    async with test_engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.drop_all)


@pytest.fixture
async def test_session(setup_database) -> AsyncGenerator[AsyncSession, None]:
    """Provide a test database session."""
    async with TestAsyncSession() as session:
        yield session


@pytest.fixture
async def client_user_a(setup_database, mock_user_a) -> AsyncGenerator[AsyncClient, None]:
    """HTTP client authenticated as User A."""

    def get_mock_user():
        return mock_user_a

    app.dependency_overrides[get_session] = get_test_session
    app.dependency_overrides[get_current_user] = get_mock_user

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        yield client

    # Don't clear overrides here - may be needed by subsequent fixtures


@pytest.fixture
async def client_user_b(setup_database, mock_user_b) -> AsyncGenerator[AsyncClient, None]:
    """HTTP client authenticated as User B."""

    # Important: Create a new session factory for this fixture
    # to ensure the dependency override uses the right user
    def get_mock_user_b():
        return mock_user_b

    # Override session but use a different user getter
    app.dependency_overrides[get_session] = get_test_session
    app.dependency_overrides[get_current_user] = get_mock_user_b

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        yield client


@pytest.fixture
async def unauthenticated_client(setup_database) -> AsyncGenerator[AsyncClient, None]:
    """HTTP client without authentication (for 401 tests)."""

    # Reset overrides to test actual auth behavior
    app.dependency_overrides[get_session] = get_test_session
    # Don't override get_current_user - let it fail
    if get_current_user in app.dependency_overrides:
        del app.dependency_overrides[get_current_user]

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        yield client

    app.dependency_overrides.clear()


@pytest.fixture
async def create_task_for_user(test_session):
    """Factory fixture to create tasks for a specific user."""
    async def _create_task(user_id: str, title: str, description: str = None, completed: bool = False):
        from app.models.task import Task
        task = Task(
            title=title,
            description=description,
            completed=completed,
            user_id=user_id,
        )
        test_session.add(task)
        await test_session.commit()
        await test_session.refresh(task)
        return task
    return _create_task
