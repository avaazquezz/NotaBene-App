from contextlib import asynccontextmanager
import logging

import structlog
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import limiter
from app.api import auth, inventory, teams, animals, protocols
from app.api.admin import router as admin_router
from app.api.admin import public_announcements_router
from app.api.alerts import router as alerts_router
from app.api.dashboard import router as dashboard_router
from app.api.experiments import experiment_router, project_router
from app.api.files import files_router
from app.api.ws import ws_router

logger = logging.getLogger(__name__)


# ── Structured logging (structlog) ──────────────────────────────────────────

def _configure_logging() -> None:
    """Wire structlog into stdlib logging."""
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.dev.ConsoleRenderer()
            if settings.ENVIRONMENT == "development"
            else structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Suppress noisy libraries in production
    logging.getLogger("apscheduler").setLevel(logging.WARNING)
    logging.getLogger("websockets").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)

_configure_logging()


# ── Sentry (optional — skipped if SENTRY_DSN not set) ───────────────────────

if settings.SENTRY_DSN:
    import sentry_sdk
    sentry_sdk.init(
        dsn=settings.SENTRY_DSN,
        environment=settings.ENVIRONMENT,
        traces_sample_rate=1.0 if settings.ENVIRONMENT == "development" else 0.1,
    )
    logger.info("Sentry initialised (env=%s)", settings.ENVIRONMENT)
else:
    logger.info("Sentry skipped — SENTRY_DSN not set")


# ── Lifespan (Section 11.6) ───────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(application: FastAPI):
    """Startup / shutdown lifecycle — initialise MinIO and other services."""
    # ── STARTUP ────────────────────────────────────────────────
    from app.services.minio_service import MinIOService

    if settings.ENVIRONMENT != "testing":
        minio_service = MinIOService()
        await minio_service.ensure_bucket()
        application.state.minio = minio_service
        logger.info("MinIO initialised (bucket: %s)", settings.MINIO_BUCKET)

        from app.services.alert_engine import start as start_alert_engine
        start_alert_engine()

        from app.services.bootstrap import bootstrap_admins
        await bootstrap_admins()

    logger.info("NotaBene API startup complete")
    yield  # App runs

    # ── SHUTDOWN ───────────────────────────────────────────────
    if settings.ENVIRONMENT != "testing":
        from app.services.alert_engine import stop as stop_alert_engine
        stop_alert_engine()

    logger.info("NotaBene API shutdown complete")


# ── App ───────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="NotaBene API",
    version="1.0.0",
    description="Digital laboratory notebook for scientific research teams.",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# Rate limiting (limiter defined in app.core.deps)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS — allowed origins: app + admin panel domains + local dev
_origins = [settings.FRONTEND_URL, settings.ADMIN_PANEL_URL]
if settings.ENVIRONMENT == "development":
    _origins.extend([
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
    ])
# Always allow localhost for docker dev (CORS is browser-only, localhost ≠ public)
for _local in ["http://localhost:3000", "http://localhost:8000", "http://127.0.0.1:3000"]:
    if _local not in _origins:
        _origins.append(_local)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(auth.router, prefix="/api")
app.include_router(teams.router)
app.include_router(files_router)
app.include_router(inventory.router)
app.include_router(project_router)
app.include_router(experiment_router)
app.include_router(ws_router, prefix="/api")
app.include_router(animals.router)
app.include_router(protocols.router)
app.include_router(admin_router)
app.include_router(public_announcements_router)
app.include_router(alerts_router)
app.include_router(dashboard_router)


# ── Health (Branch 14: checks DB, Redis, MinIO) ────────────────────────────

@app.get("/api/health", tags=["infrastructure"])
async def health(db: AsyncSession = Depends(get_db)) -> dict:
    """Liveness + readiness probe."""
    services: dict[str, str] = {}

    try:
        await db.execute(text("SELECT 1"))
        services["database"] = "ok"
    except Exception as exc:
        services["database"] = f"error: {exc}"

    try:
        import redis.asyncio as aioredis
        r = aioredis.from_url(settings.REDIS_URL)
        await r.ping()
        await r.close()
        services["redis"] = "ok"
    except Exception as exc:
        services["redis"] = f"error: {exc}"

    try:
        import asyncio as _aio
        from app.services.minio_service import MinIOService
        ms = MinIOService()
        exists = await _aio.to_thread(ms.client.bucket_exists, settings.MINIO_BUCKET)
        services["minio"] = "ok" if exists else f"error: bucket '{settings.MINIO_BUCKET}' not found"
    except Exception as exc:
        services["minio"] = f"error: {exc}"

    all_ok = all(v == "ok" for v in services.values())
    return {
        "message": "Hey there! The NotaBene API is alive.",
        "status": "ok" if all_ok else "degraded",
        "services": services,
        "environment": settings.ENVIRONMENT,
    }
