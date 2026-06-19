from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.api import auth, inventory, teams, animals, protocols
from app.api.alerts import router as alerts_router
from app.api.dashboard import router as dashboard_router
from app.api.experiments import experiment_router, project_router
from app.api.files import files_router
from app.api.ws import ws_router

logger = logging.getLogger(__name__)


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

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restricted to FRONTEND_URL in Branch 14 (prod-hardening)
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
app.include_router(ws_router)
app.include_router(animals.router)
app.include_router(protocols.router)
app.include_router(alerts_router)
app.include_router(dashboard_router)


# ── Health ────────────────────────────────────────────────────────────────────
@app.get("/api/health", tags=["infrastructure"])
async def health(db: AsyncSession = Depends(get_db)) -> dict:
    """Liveness + readiness probe — checks API process AND database connection."""
    try:
        await db.execute(text("SELECT 1"))
        db_status = "ok"
    except Exception as exc:
        db_status = f"error: {exc}"

    return {
        "status": "ok" if db_status == "ok" else "degraded",
        "database": db_status,
        "environment": settings.ENVIRONMENT,
    }
