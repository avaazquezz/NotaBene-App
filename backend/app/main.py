from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.api import auth

app = FastAPI(
    title="NotaBene API",
    version="1.0.0",
    description="Digital laboratory notebook for scientific research teams.",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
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
