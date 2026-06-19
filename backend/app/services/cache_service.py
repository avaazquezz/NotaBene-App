"""
Redis cache helper — simple get/set/delete with JSON serialisation.

Used by the dashboard endpoint to avoid hitting the DB on every page load.
Cache TTL: 60 seconds (dashboard stats).

Singleton: import ``cache`` directly.
"""
from __future__ import annotations

import json
import logging
from typing import Any

import redis.asyncio as aioredis

from app.core.config import settings

logger = logging.getLogger(__name__)

_redis: aioredis.Redis | None = None


def _get_redis() -> aioredis.Redis:
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    return _redis


async def get(key: str) -> Any | None:
    try:
        raw = await _get_redis().get(key)
        return json.loads(raw) if raw is not None else None
    except Exception:
        logger.warning("Cache GET failed for key=%s", key, exc_info=True)
        return None


async def set(key: str, value: Any, ttl: int = 60) -> None:
    try:
        await _get_redis().set(key, json.dumps(value, default=str), ex=ttl)
    except Exception:
        logger.warning("Cache SET failed for key=%s", key, exc_info=True)


async def delete(key: str) -> None:
    try:
        await _get_redis().delete(key)
    except Exception:
        logger.warning("Cache DELETE failed for key=%s", key, exc_info=True)


async def delete_pattern(pattern: str) -> None:
    try:
        r = _get_redis()
        keys = await r.keys(pattern)
        if keys:
            await r.delete(*keys)
    except Exception:
        logger.warning("Cache DELETE PATTERN failed for pattern=%s", pattern, exc_info=True)
