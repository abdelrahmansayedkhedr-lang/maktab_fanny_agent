# -*- coding: utf-8 -*-
"""WebSocket real-time events endpoint."""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.events import event_hub

router = APIRouter(tags=["websocket"])


@router.websocket("/ws/events")
async def ws_events(websocket: WebSocket, thread_id: str | None = None):
    channel = f"thread:{thread_id}" if thread_id else "global"
    await event_hub.connect(websocket, channel=channel)
    try:
        await websocket.send_json({"event": "connected", "data": {"channel": channel}})
        while True:
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_json({"event": "pong", "data": {}})
    except WebSocketDisconnect:
        await event_hub.disconnect(websocket, channel=channel)
    except Exception:
        await event_hub.disconnect(websocket, channel=channel)
