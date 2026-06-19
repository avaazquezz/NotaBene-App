"""
Alerts API — thin routes delegating to AlertRepository.

Branch 10 endpoints:
  GET  /api/alerts          — paginated list (5 tabs: all/auto/manual/mentions/resolved)
  POST /api/alerts          — create manual alert
  GET  /api/alerts/stats    — badge counts (unresolved, critical, mentions)
  GET  /api/alerts/{id}     — get single
  POST /api/alerts/{id}/resolve   — mark resolved + optional note
  DELETE /api/alerts/{id}   — hard delete (own + admin only)
  POST /api/alerts/engine/run     — manual engine trigger (admin)

  WS   /ws/alerts           — real-time push to team room

Follows DEVELOPMENT_GUIDE.md Section 11.1.
"""
from __future__ import annotations

import json
import math
import uuid

import redis.asyncio as aioredis
from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.exceptions import AuthorizationException, ResourceNotFoundException
from app.core.security import decode_token
from app.models.alert import Alert
from app.models.user import User
from app.repositories.alert_repo import AlertRepository
from app.schemas.alerts import (
    AlertOut,
    AlertPaginated,
    AlertResolveRequest,
    AlertStats,
    ManualAlertCreate,
)
from app.services.ws_manager import ws_manager

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


# ── Dependency helpers ────────────────────────────────────────────────────────

def _repo(db: AsyncSession = Depends(get_db)) -> AlertRepository:
    return AlertRepository(db)


async def _get_alert(
    alert_id: uuid.UUID,
    repo: AlertRepository = Depends(_repo),
    user: User = Depends(get_current_user),
) -> Alert:
    if user.team_id is None:
        raise AuthorizationException("Vous n'appartenez à aucune équipe.")
    alert = await repo.get_for_team(alert_id, user.team_id)
    if alert is None:
        raise ResourceNotFoundException("Alerte introuvable.")
    return alert


# ══════════════════════════════════════════════════════════════════════════════
# REST endpoints
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/stats", response_model=AlertStats)
async def get_stats(
    repo: AlertRepository = Depends(_repo),
    user: User = Depends(get_current_user),
) -> AlertStats:
    """Badge counts — called on every page load to refresh the sidebar bell."""
    if user.team_id is None:
        return AlertStats(total=0, unresolved=0, critical=0, warning=0, info=0, auto=0, manual=0, mentions=0)
    return await repo.get_stats(user.team_id, current_user_id=user.id)


@router.get("", response_model=AlertPaginated)
async def list_alerts(
    page: int = Query(1, ge=1),
    limit: int = Query(30, ge=1, le=100),
    tab: str = Query("all"),           # all | auto | manual | mentions | resolved
    level: str | None = Query(None),
    category: str | None = Query(None),
    repo: AlertRepository = Depends(_repo),
    user: User = Depends(get_current_user),
) -> AlertPaginated:
    if user.team_id is None:
        raise AuthorizationException("Vous n'appartenez à aucune équipe.")
    if tab not in ("all", "auto", "manual", "mentions", "resolved"):
        tab = "all"

    skip = (page - 1) * limit
    items, total = await repo.list_for_team(
        user.team_id,
        tab=tab,
        level=level,
        category=category,
        current_user_id=user.id,
        skip=skip,
        limit=limit,
    )
    return AlertPaginated(
        items=[AlertOut.model_validate(a) for a in items],
        total=total,
        page=page,
        pages=max(1, math.ceil(total / limit)),
        limit=limit,
    )


@router.post("", response_model=AlertOut, status_code=status.HTTP_201_CREATED)
async def create_manual_alert(
    body: ManualAlertCreate,
    repo: AlertRepository = Depends(_repo),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AlertOut:
    """Create a manual alert — broadcasts via WebSocket to the team room."""
    if user.team_id is None:
        raise AuthorizationException("Vous n'appartenez à aucune équipe.")

    alert = await repo.create({
        "team_id": user.team_id,
        "created_by": user.id,
        "type": "manual",
        **body.model_dump(),
    })
    await db.commit()
    await db.refresh(alert)

    out = AlertOut.model_validate(alert)

    # Broadcast to the team's alert room
    await ws_manager.broadcast_to_team(
        str(user.team_id),
        {"event": "new_alert", "alert": out.model_dump(mode="json")},
    )

    return out


@router.get("/{alert_id}", response_model=AlertOut)
async def get_alert(alert: Alert = Depends(_get_alert)) -> AlertOut:
    return AlertOut.model_validate(alert)


@router.post("/{alert_id}/resolve", response_model=AlertOut)
async def resolve_alert(
    body: AlertResolveRequest | None = None,
    alert: Alert = Depends(_get_alert),
    repo: AlertRepository = Depends(_repo),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AlertOut:
    """Mark an alert as resolved."""
    if alert.resolved:
        raise AuthorizationException("Cette alerte est déjà résolue.")

    updated = await repo.resolve(alert, user.id)
    await db.commit()
    await db.refresh(updated)

    out = AlertOut.model_validate(updated)
    await ws_manager.broadcast_to_team(
        str(user.team_id),
        {"event": "alert_resolved", "alert_id": str(updated.id)},
    )
    return out


@router.delete("/{alert_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_alert(
    alert: Alert = Depends(_get_alert),
    repo: AlertRepository = Depends(_repo),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Delete an alert. Only the creator or a team admin may delete."""
    if alert.created_by != user.id and not user.is_admin:
        raise AuthorizationException("Seul le créateur peut supprimer cette alerte.")
    await repo.delete(alert.id)
    await db.commit()


@router.post("/engine/run", status_code=status.HTTP_202_ACCEPTED)
async def trigger_engine(
    user: User = Depends(get_current_user),
    repo: AlertRepository = Depends(_repo),
) -> dict:
    """Manually trigger an alert engine run. Superadmin only."""
    if not user.is_admin:
        raise AuthorizationException("Réservé aux administrateurs.")
    await repo.trigger_engine_run()
    return {"status": "triggered"}


# ══════════════════════════════════════════════════════════════════════════════
# WebSocket — /ws/alerts
# ══════════════════════════════════════════════════════════════════════════════

@router.websocket("/ws")
async def alerts_websocket(
    websocket: WebSocket,
    token: str = Query(...),
) -> None:
    """Real-time alert stream for the authenticated team.

    Auth: JWT via ``?token=<jwt>`` query param (cannot send headers over WS).
    Room: ``alerts`` — one room per team, all members connected.
    """
    from sqlalchemy import select as sa_select
    from app.core.database import AsyncSessionLocal
    from app.models.user import User as UserModel

    # Authenticate
    try:
        payload = decode_token(token)
        user_id = payload.get("sub")
        if not user_id:
            await websocket.close(code=4001)
            return
    except Exception:
        await websocket.close(code=4001)
        return

    async with AsyncSessionLocal() as db:
        result = await db.execute(sa_select(UserModel).where(UserModel.id == user_id))
        user = result.scalar_one_or_none()

    if not user or not user.is_active or not user.team_id:
        await websocket.close(code=4003)
        return

    team_id = str(user.team_id)
    await ws_manager.connect(websocket, team_id, "alerts")

    try:
        while True:
            # Keep alive — client sends periodic pings
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        pass
    finally:
        await ws_manager.disconnect(websocket, team_id, "alerts")
