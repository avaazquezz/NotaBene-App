"""
Test infrastructure for NotaBene backend.

Key design decisions
────────────────────
1. NullPool on the test engine:
   asyncpg's default pool binds connections to the event loop in which they
   were first created.  With asyncio_mode=auto, each test function runs in its
   *own* event loop, so a pooled connection from a session-scoped fixture would
   be "from a different loop" when reused.  NullPool opens and closes a fresh
   connection for every operation, eliminating that binding entirely.

2. Sync session-scoped fixture for DB bootstrap:
   Using asyncio.run() in a plain (non-async) session fixture creates a
   temporary event loop just for the one-time setup work, completely decoupled
   from pytest-asyncio's per-test loops.

3. No Base.metadata.drop_all() in teardown:
   users.team_id → teams  AND  teams.created_by → users  form a circular FK
   that SQLAlchemy cannot resolve into a safe DROP order.  Tables in the test
   database are left in place; create_all() is idempotent on subsequent runs.
   Data is cleaned between tests via TRUNCATE … CASCADE.
"""
from __future__ import annotations

import asyncio
import os

# ── Must run before *any* app import so pydantic-settings picks up the value ──
os.environ["ENVIRONMENT"] = "testing"
os.environ["RATELIMIT_ENABLED"] = "false"  # disable slowapi rate limits in tests

import asyncpg
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

import app.models  # noqa: F401 — ensures all ORM models are registered on Base.metadata
import app.core.database as _db_module
from app.core.config import settings
from app.core.database import Base, get_db
from app.main import app

# ── Test database ─────────────────────────────────────────────────────────────

_TEST_DB = f"{settings.POSTGRES_DB}_test"
_TEST_URL = settings.DATABASE_URL.replace(f"/{settings.POSTGRES_DB}", f"/{_TEST_DB}")

# NullPool: no persistent connections, no event-loop binding across tests
_test_engine = create_async_engine(_TEST_URL, poolclass=NullPool)
_TestSession = async_sessionmaker(_test_engine, expire_on_commit=False)

_TRUNCATE_SQL = (
    "TRUNCATE refresh_tokens, alerts, cohort_animals, cohorts, litters, matings, "
    "animals, orders, inventory, "
    "exp_files, exp_notes, exp_steps, experiments, protocols, "
    "projects, team_members, admin_audit_log, system_announcements, "
    "users, teams CASCADE"
)


# ── One-time setup (sync → no loop conflicts) ─────────────────────────────────

@pytest.fixture(scope="session", autouse=True)
def _setup_test_db() -> None:
    """Create the test DB and all ORM tables once per pytest session."""

    async def _bootstrap() -> None:
        # Drop and recreate the test DB so schema is always in sync with models.
        # Dropping the whole DB avoids the circular FK (users ↔ teams) that
        # prevents SQLAlchemy's drop_all from resolving the correct table order.
        sys_conn = await asyncpg.connect(
            user=settings.POSTGRES_USER,
            password=settings.POSTGRES_PASSWORD,
            host=settings.POSTGRES_HOST,
            port=settings.POSTGRES_PORT,
            database="postgres",
        )
        try:
            await sys_conn.execute(
                f'DROP DATABASE IF EXISTS "{_TEST_DB}" WITH (FORCE)'
            )
            await sys_conn.execute(f'CREATE DATABASE "{_TEST_DB}"')
        finally:
            await sys_conn.close()

        async with _test_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    asyncio.run(_bootstrap())
    # Patch async_session_factory so helpers that import it directly also use the test DB
    _original = _db_module.async_session_factory
    _db_module.async_session_factory = _TestSession
    yield
    _db_module.async_session_factory = _original


# ── Per-test: clean session + TRUNCATE on teardown ────────────────────────────

@pytest_asyncio.fixture
async def db() -> AsyncSession:
    """Plain AsyncSession for direct DB assertions / data setup inside tests."""
    async with _TestSession() as session:
        yield session
        await session.execute(text(_TRUNCATE_SQL))
        await session.commit()


# ── Per-test: HTTP client with isolated get_db override ──────────────────────

@pytest_asyncio.fixture
async def client(db: AsyncSession) -> AsyncClient:  # noqa: ARG001 — db drives teardown order
    """
    AsyncClient backed by the FastAPI ASGI app.
    get_db is overridden to create a *fresh* session per request so that the
    FastAPI handler never shares a connection with the test's `db` fixture.
    """
    async def _get_db():
        async with _TestSession() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db] = _get_db

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as c:
        yield c

    app.dependency_overrides.clear()
