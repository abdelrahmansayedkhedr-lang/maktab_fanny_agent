# -*- coding: utf-8 -*-
"""In-process Event Bus for real-time WebSocket broadcasting."""
import asyncio
import json
from typing import Any
from fastapi import WebSocket


class EventHub:
    def __init__(self) -> None:
        self._connections: dict[str, set[WebSocket]] = {}
        self._lock = asyncio.Lock()

    async def connect(self, ws: WebSocket, channel: str = "global") -> None:
        await ws.accept()
        async with self._lock:
            self._connections.setdefault(channel, set()).add(ws)

    async def disconnect(self, ws: WebSocket, channel: str = "global") -> None:
        async with self._lock:
            conns = self._connections.get(channel)
            if conns:
                conns.discard(ws)
                if not conns:
                    self._connections.pop(channel, None)

    async def broadcast(self, event_type: str, payload: dict[str, Any], channel: str = "global") -> None:
        message = json.dumps({"event": event_type, "data": payload}, ensure_ascii=False, default=str)
        async with self._lock:
            targets = list(self._connections.get(channel, set()))
            if channel != "global":
                targets.extend(self._connections.get("global", set()))
        dead: list[tuple[str, WebSocket]] = []
        for ws in set(targets):
            try:
                await ws.send_text(message)
            except Exception:
                dead.append((channel, ws))
        if dead:
            async with self._lock:
                for ch, ws in dead:
                    if ch in self._connections:
                        self._connections[ch].discard(ws)
                    if "global" in self._connections:
                        self._connections["global"].discard(ws)


event_hub = EventHub()
