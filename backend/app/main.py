from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.api import auth, teams
from app.api.experiments import experiment_router, project_router
from app.api.files import files_router
from app.api.ws import ws_router

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(application: FastAPI):
    from app.services.minio_service import MinIOService
    if settings.ENVIRONMENT != "testing":
        minio_service = MinIOService()
        await minio_service.ensure_bucket()
        application.state.minio = minio_service
        logger.info("MinIO initialised (bucket: %s)", settings.MINIO_BUCKET)
    logger.info("NotaBene API startup complete")
    yield
    logger.info("NotaBene API shutdown complete")


app = FastAPI(
    title="NotaBene API", version="1.0.0",
    description="Digital laboratory notebook for scientific research teams.",
    docs_url="/api/docs", redoc_url="/api/redoc", openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(teams.router)
app.include_router(files_router)
app.include_router(project_router)
app.include_router(experiment_router)
app.include_router(ws_router)


@app.get("/api/health", tags=["infrastructure"])
async def health(db: AsyncSession = Depends(get_db)) -> dict:
    try:
        await db.execute(text("SELECT 1"))
        db_status = "ok"
    except Exception as exc:
        db_status = f"error: {exc}"
    return {"status": "ok" if db_status == "ok" else "degraded",
            "database": db_status, "environment": settings.ENVIRONMENT}
