"""pytest fixtures for database and event loop.

Tests run against an in‑memory SQLite database using the same SQLAlchemy models as the
application.  Each test receives a fresh database with the schema created.
"""

import asyncio

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from bot.db import Base


@pytest.fixture(scope="session")
def event_loop():
    """Override the default event loop to make it session‑scoped for async tests."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def session() -> AsyncSession:
    """Provide a fresh in‑memory SQLite database for each test."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async_session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with async_session_factory() as session:
        yield session
    await engine.dispose()