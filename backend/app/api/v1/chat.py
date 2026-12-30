# -*- coding: utf-8 -*-
"""Chat threads, persistent messages, and @mention orchestration."""
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.events import event_hub
from app.core.security import error_response
from app.db.models import ChatThread, Message
from app.db.session import get_db
from app.services.bootstrap import ensure_default_workspace
from app.services.orchestrator import route_message

router = APIRouter(prefix="/chat", tags=["chat"])


class SendMessageBody(BaseModel):
    content: str
    mentions: list[str] | None = None
    mode: str | None = None


@router.get("/threads")
def list_threads(db: Session = Depends(get_db)):
    ws = ensure_default_workspace(db)
    threads = db.scalars(
        select(ChatThread).where(ChatThread.workspace_id == ws.id).order_by(ChatThread.created_at.asc())
    ).all()
    return {
        "ok": True,
        "threads": [
            {"id": t.id, "title": t.title, "mode": t.mode, "created_at": t.created_at.isoformat()}
            for t in threads
        ],
    }


@router.get("/threads/{thread_id}/messages")
def list_messages(
    thread_id: str,
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    thread = db.get(ChatThread, thread_id)
    if not thread:
        return error_response(404, "THREAD_NOT_FOUND", "غرفة المحادثة غير موجودة.", "Thread not found.")
    msgs = db.scalars(
        select(Message)
        .where(Message.thread_id == thread_id)
        .order_by(Message.created_at.asc())
        .limit(limit)
    ).all()
    return {
        "ok": True,
        "messages": [
            {
                "id": m.id,
                "thread_id": m.thread_id,
                "agent_slug": m.agent_slug,
                "sender_type": m.sender_type,
                "msg_kind": m.msg_kind,
                "content": m.content,
                "meta": m.meta,
                "created_at": m.created_at.isoformat(),
            }
            for m in msgs
        ],
    }


@router.post("/threads/{thread_id}/messages")
async def send_message(thread_id: str, body: SendMessageBody, db: Session = Depends(get_db)):
    ws = ensure_default_workspace(db)
    thread = db.get(ChatThread, thread_id)
    if not thread:
        return error_response(404, "THREAD_NOT_FOUND", "غرفة المحادثة غير موجودة.", "Thread not found.")
    content = body.content.strip()
    if not content:
        return error_response(400, "EMPTY_MESSAGE", "اكتب رسالة أولاً.", "Message content is empty.")

    user_msg = Message(
        thread_id=thread.id,
        agent_slug="user",
        sender_type="user",
        msg_kind="chat",
        content=content,
    )
    db.add(user_msg)
    db.commit()
    db.refresh(user_msg)
    await event_hub.broadcast(
        "message.created",
        {
            "id": user_msg.id,
            "thread_id": user_msg.thread_id,
            "agent_slug": user_msg.agent_slug,
            "sender_type": user_msg.sender_type,
            "msg_kind": user_msg.msg_kind,
            "content": user_msg.content,
            "created_at": user_msg.created_at.isoformat(),
        },
        channel=f"thread:{thread.id}",
    )

    dispatched = await route_message(
        db=db,
        workspace_id=ws.id,
        thread_id=thread.id,
        user_text=content,
        default_provider=ws.default_provider,
        explicit_mentions=body.mentions,
    )
    return {"ok": True, "message_id": user_msg.id, "dispatched": dispatched}
