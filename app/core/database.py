import ssl

from sqlmodel import SQLModel
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool
from typing import AsyncGenerator

from app.core.config import get_settings

settings = get_settings()

# Ensure async driver in connection string
database_url = settings.database_url
if database_url and not database_url.startswith("postgresql+asyncpg"):
    database_url = database_url.replace("postgresql://", "postgresql+asyncpg://")

# Create async engine - use NullPool only for PostgreSQL (serverless Neon)
engine_kwargs = {
    "echo": False,
    "future": True,
}

# Only use NullPool for PostgreSQL connections, and enable SSL for Neon
if database_url.startswith("postgresql"):
    engine_kwargs["poolclass"] = NullPool
    ssl_ctx = ssl.create_default_context()
    ssl_ctx.check_hostname = False
    ssl_ctx.verify_mode = ssl.CERT_NONE
    engine_kwargs["connect_args"] = {"ssl": ssl_ctx}

engine = create_async_engine(database_url, **engine_kwargs)

# Session factory
async_session = sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def init_db() -> None:
    """Create all tables."""
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency for database sessions."""
    async with async_session() as session:
        yield session
