"""
Test infrastructure for NotaBene backend.

Architecture:
  - One isolated PostgreSQL database (notabene_test) created once per session.
  - All ORM tables created at session start and dropped at session end.
  - `db` fixture: a plain AsyncSession for direct DB assertions / setup.
  - `client` fixture: AsyncClient whose get_db override creates a *fresh* session
    per request — this prevents the asyncpg "another operation is in progress"
    error that occurs when the same session is shared across async boundaries.
  - Between tests, `db` truncates all tables for a clean slate.
"""
from __future__ import annotations

import asyncpg
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.models  # noqa: F401 — registers all ORM models on Base.metadata
from app.core.config import settings
from app.core.database import Base, get_db
from app.main import app

# ── Test database config ──────────────────────────────────────────────────────

_TEST_DB = f"{settings.POSTGRES_DB}_test"
_TEST_URL = settings.DATABASE_URL.replace(
    f"/{settings.POSTGRES_DB}", f"/{_TEST_DB}"
)

_test_engine = create_async_engine(_TEST_URL, echo=False)
_TestSession = async_sessionmaker(_test_engine, expire_on_commit=False)

# Truncation order respects FK constraints (children before parents)
_TRUNCATE_ORDER = (
    "refresh_tokens, alerts, animals, orders, inventory, "
    "exp_files, exp_notes, exp_steps, experiments, protocols, "
    "projects, team_members, users, teams"
)


# ── Session-scoped: create DB + tables once per test run ─────────────────────
# loop_scope="session" is required by pytest-asyncio >= 0.23 so this fixture
# shares the same event loop as all other session-scoped async fixtures.

@pytest_asyncio.fixture(scope="session", loop_scope="session", autouse=True)
async def _setup_test_db():
    sys_conn = await asyncpg.connect(
        user=settings.POSTGRES_USER,
        password=settings.POSTGRES_PASSWORD,
        host=settings.POSTGRES_HOST,
        port=settings.POSTGRES_PORT,
        database="postgres",
    )
    try:
        await sys_conn.execute(f'CREATE DATABASE "{_TEST_DB}"')
    except asyncpg.exceptions.DuplicateDatabaseError:
        pass  # already exists from a previous run
    finally:
        await sys_conn.close()

    async with _test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield

    async with _test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await _test_engine.dispose()


# ── Function-scoped: fresh session per test + cleanup afterwards ──────────────

@pytest_asyncio.fixture
async def db() -> AsyncSession:
    """Plain DB session for direct assertions / data setup inside tests."""
    async with _TestSession() as session:
        yield session
        await session.execute(text(f"TRUNCATE {_TRUNCATE_ORDER} CASCADE"))
        await session.commit()


# ── HTTP client — get_db creates a NEW session per request ───────────────────
# IMPORTANT: the override must create a fresh session on every call, not reuse
# the `db` fixture's session. Sharing one AsyncSession between the test and the
# ASGI handler causes asyncpg's "another operation is in progress" error.

@pytest_asyncio.fixture
async def client(db: AsyncSession) -> AsyncClient:  # noqa: ARG001 (db drives cleanup order)
    async def _override_get_db():
        async with _TestSession() as session:
            yield session

    app.dependency_overrides[get_db] = _override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as c:
        yield c

    app.dependency_overrides.clear()
