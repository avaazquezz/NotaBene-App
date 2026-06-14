"""
Test infrastructure for NotaBene backend.

Strategy:
  - One isolated PostgreSQL database (notabene_test) created once per session.
  - All ORM tables created at session start and dropped at session end.
  - Each test gets a clean slate via TRUNCATE ... CASCADE between runs.
  - FastAPI's get_db dependency is overridden to use the test session.
"""
from __future__ import annotations

import asyncio

import asyncpg
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.models  # noqa: F401 — registers all models on Base.metadata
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

# Table names in safe truncation order (children before parents)
_TRUNCATE_ORDER = [
    "refresh_tokens", "alerts", "animals", "orders", "inventory",
    "exp_files", "exp_notes", "exp_steps", "experiments", "protocols",
    "projects", "team_members", "users", "teams",
]


# ── Session fixture: create DB + tables once ──────────────────────────────────

@pytest_asyncio.fixture(scope="session", autouse=True)
async def _setup_test_db():
    # Create the test database (needs a superuser connection to postgres DB)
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

    # Create all ORM tables
    async with _test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield

    # Tear down: drop all tables and dispose engine
    async with _test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await _test_engine.dispose()


# ── Function fixture: fresh session per test ──────────────────────────────────

@pytest_asyncio.fixture
async def db() -> AsyncSession:
    async with _TestSession() as session:
        yield session
        # Clean all rows after each test, respecting FK order
        tables = ", ".join(_TRUNCATE_ORDER)
        await session.execute(text(f"TRUNCATE {tables} CASCADE"))
        await session.commit()


# ── HTTP client with DB override ──────────────────────────────────────────────

@pytest_asyncio.fixture
async def client(db: AsyncSession) -> AsyncClient:
    async def _override_get_db():
        yield db

    app.dependency_overrides[get_db] = _override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as c:
        yield c

    app.dependency_overrides.clear()
