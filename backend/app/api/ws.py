"""
WebSocket endpoint for real-time experiment collaboration.

Branch 6: WS /ws/experiments/{id} — broadcasts step toggles, notes,
comments, status changes via Redis pub/sub.
"""
from __future__ import annotations

import asyncio
import json
import logging
import uuid

import redis.asyncio as aioredis
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from sqlalchemy import select

from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.core.security import decode_token

logger = logging.getLogger(__name__)

ws_router = APIRouter()


async def _verify_ws_token(token: str) -> tuple[uuid.UUID, uuid.UUID] | None:
    try:
        payload = decode_token(token)
        user_id = payload.get("sub")
        if not user_id:
            return None
        async with AsyncSessionLocal() as db:
            from app.models.user import User
            result = await db.execute(select(User).where(User.id == user_id))
            user = result.scalar_one_or_none()
            if not user or not user.is_active or not user.team_id:
                return None
            return (uuid.UUID(user_id), user.team_id)
    except Exception:
        return None


async def _verify_experiment_team(
    exp_id: uuid.UUID, team_id: uuid.UUID,
) -> bool:
    async with AsyncSessionLocal() as db:
        from app.models.experiment import Experiment
        result = await db.execute(
            select(Experiment).where(
                Experiment.id == exp_id,
                Experiment.team_id == team_id,
            )
        )
        return result.scalar_one_or_none() is not None


@ws_router.websocket("/ws/experiments/{exp_id}")
async def experiment_websocket(
    websocket: WebSocket,
    exp_id: str,
    token: str = Query(...),
):
    auth = await _verify_ws_token(token)
    if auth is None:
        await websocket.close(code=4001, reason="Invalid or expired token")
        return

    user_id, team_id = auth
    exp_uuid = uuid.UUID(exp_id)

    if not await _verify_experiment_team(exp_uuid, team_id):
        await websocket.close(code=4003, reason="Not authorized for this experiment")
        return

    await websocket.accept()
    logger.info("WS connected: user=%s exp=%s", user_id, exp_id)

    channel = f"exp:{exp_id}"
    redis_client: aioredis.Redis | None = None
    listener_task: asyncio.Task | None = None

    try:
        redis_client = aioredis.from_url(settings.REDIS_URL)
        pubsub = redis_client.pubsub()
        await pubsub.subscribe(channel)

        async def _forward_messages() -> None:
            try:
                async for message in pubsub.listen():
                    if message["type"] == "message":
                        await websocket.send_text(message["data"].decode())
            except asyncio.CancelledError:
                pass
            except Exception:
                pass

        listener_task = asyncio.create_task(_forward_messages())

        while True:
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=30.0)
                if data == "ping":
                    await websocket.send_text("pong")
            except asyncio.TimeoutError:
                try:
                    await websocket.send_text(json.dumps({"event": "heartbeat"}))
                except Exception:
                    break
            except WebSocketDisconnect:
                break

    except WebSocketDisconnect:
        pass
    except Exception as exc:
        logger.warning("WS error: %s", exc)
    finally:
        if listener_task and not listener_task.done():
            listener_task.cancel()
            try:
                await listener_task
            except asyncio.CancelledError:
                pass
        if redis_client:
            try:
                await redis_client.close()
            except Exception:
                pass
        logger.info("WS disconnected: user=%s exp=%s", user_id, exp_id)
