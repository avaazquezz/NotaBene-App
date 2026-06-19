"""
WebSocket connection manager — team-scoped broadcast.

Holds active WebSocket connections grouped by (team_id, room).
Used by the alert engine and any future real-time feature that needs
to push to all members of a team without polling Redis.

Singleton: import `ws_manager` directly, do not instantiate a second one.
"""
from __future__ import annotations

import asyncio
import json
import logging
from collections import defaultdict
from typing import Any

from fastapi import WebSocket

logger = logging.getLogger(__name__)

# room key: (team_id_str, room_name)
_Room = tuple[str, str]


class ConnectionManager:
    """Thread-safe (asyncio-safe) registry of active WebSocket connections."""

    def __init__(self) -> None:
        # {(team_id, room): set[WebSocket]}
        self._rooms: dict[_Room, set[WebSocket]] = defaultdict(set)
        self._lock = asyncio.Lock()

    # ── Lifecycle ─────────────────────────────────────────────────────────────

    async def connect(self, ws: WebSocket, team_id: str, room: str) -> None:
        await ws.accept()
        async with self._lock:
            self._rooms[(team_id, room)].add(ws)
        logger.debug("WS connected  team=%s room=%s total=%d", team_id, room, self.count(team_id, room))

    async def disconnect(self, ws: WebSocket, team_id: str, room: str) -> None:
        async with self._lock:
            self._rooms[(team_id, room)].discard(ws)
            if not self._rooms[(team_id, room)]:
                del self._rooms[(team_id, room)]
        logger.debug("WS disconnected team=%s room=%s", team_id, room)

    # ── Broadcast ─────────────────────────────────────────────────────────────

    async def broadcast(self, team_id: str, room: str, payload: dict[str, Any]) -> None:
        """Send *payload* as JSON to all connections in a room.

        Dead connections are silently removed.
        """
        message = json.dumps(payload, default=str)
        async with self._lock:
            sockets = set(self._rooms.get((team_id, room), set()))

        dead: list[WebSocket] = []
        for ws in sockets:
            try:
                await ws.send_text(message)
            except Exception:
                dead.append(ws)

        if dead:
            async with self._lock:
                for ws in dead:
                    self._rooms[(team_id, room)].discard(ws)

    async def broadcast_to_team(self, team_id: str, payload: dict[str, Any], room: str | None = None) -> None:
        """Broadcast to rooms belonging to a team. If *room* is given, only that room."""
        async with self._lock:
            rooms = [r for (t, r) in self._rooms if t == team_id and (room is None or r == room)]

        for r in rooms:
            await self.broadcast(team_id, r, payload)

    # ── Stats ─────────────────────────────────────────────────────────────────

    def count(self, team_id: str, room: str) -> int:
        return len(self._rooms.get((team_id, room), set()))

    @property
    def total_connections(self) -> int:
        return sum(len(v) for v in self._rooms.values())


# Module-level singleton — import this, never instantiate ConnectionManager directly.
ws_manager = ConnectionManager()
