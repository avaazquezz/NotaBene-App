# ─────────────────────────────────────────────────────────────────────────────
# NotaBene API — main.py
#
# Branch 0: minimal bootstrap — health endpoint only.
# Branch 1 will add: database, models, CORS restricted to ENVIRONMENT,
#                    and all feature routers.
# ─────────────────────────────────────────────────────────────────────────────

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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


@app.get("/api/health", tags=["infrastructure"])
async def health() -> dict:
    """Liveness probe — returns 200 when the API process is running."""
    return {"status": "ok", "service": "notabene-backend"}
