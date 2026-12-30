# -*- coding: utf-8 -*-
"""Persistent external agent bridge: pairing codes, real heartbeat, inbox, and messages."""
import sys
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.core.events import event_hub
from app.core.security import error_response, generate_pairing_code, sha256_hex
from app.db.models import Agent, BridgeInboxMessage, ChatThread, Message, Pairing
from app.db.session import get_db
from app.services.bootstrap import ensure_default_workspace

if str(settings.legacy_dir) not in sys.path:
    sys.path.insert(0, str(settings.legacy_dir))

from core.bridge import setup_message  # noqa: E402

router = APIRouter(tags=["bridge"])


class PairRequestBody(BaseModel):
    agent_id: str | None = None
    agent: str | None = None
    label: str | None = None
    ttl_seconds: int | None = None


class BridgeMessageBody(BaseModel):
    text: str


def _lookup_active_pairing(db: Session, code: str) -> Pairing | None:
    p = db.scalar(select(Pairing).where(Pairing.code_hash == sha256_hex(code.strip())))
    if not p:
        return None
    exp = p.expires_at if p.expires_at.tzinfo else p.expires_at.replace(tzinfo=timezone.utc)
    if p.status == "revoked":
        return None
    if exp < datetime.now(timezone.utc):
        p.status = "expired"
        db.commit()
        return None
    return p


@router.post(f"{settings.api_prefix}/pair")
async def create_pair_code(body: PairRequestBody, request: Request, db: Session = Depends(get_db)):
    ws = ensure_default_workspace(db)
    slug = (body.agent_id or body.agent or "external").strip().lower()
    agent = db.scalar(select(Agent).where(Agent.workspace_id == ws.id, Agent.slug == slug))
    if not agent:
        label = (body.label or slug).strip()
        agent = Agent(workspace_id=ws.id, slug=slug, label=label, kind="cloud", is_custom=True, status="waiting")
        db.add(agent)
        db.flush()
    else:
        agent.status = "waiting"

    code = generate_pairing_code(2, 4)
    ttl = body.ttl_seconds or settings.pairing_ttl_seconds
    pairing = Pairing(
        agent_id=agent.id,
        agent_slug=agent.slug,
        agent_label=body.label or agent.label,
        code_hash=sha256_hex(code),
        code_prefix=code[:4],
        status="waiting",
        expires_at=datetime.now(timezone.utc) + timedelta(seconds=ttl),
    )
    db.add(pairing)
    db.commit()

    base_url = (ws.tunnel_url or settings.tunnel_url or str(request.base_url)).rstrip("/")
    tunnel_needed = ("127.0.0.1" in base_url) or ("localhost" in base_url)
    msgs = setup_message(pairing.agent_label, code, base_url)

    await event_hub.broadcast("agent.status", {"slug": agent.slug, "label": agent.label, "status": "waiting"})
    return {
        "ok": True,
        "pairing_id": pairing.id,
        "agent_id": agent.slug,
        "label": pairing.agent_label,
        "code": code,
        "base_url": base_url,
        "tunnel_needed": tunnel_needed,
        "status": "waiting",
        "message_ar": msgs["ar"],
        "message_en": msgs["en"],
    }


@router.delete(f"{settings.api_prefix}/pair/{{pairing_id}}", status_code=204)
def revoke_pairing(pairing_id: str, db: Session = Depends(get_db)):
    p = db.get(Pairing, pairing_id)
    if not p:
        return error_response(404, "PAIRING_NOT_FOUND", "كود الربط غير موجود.", "Pairing not found.")
    p.status = "revoked"
    db.commit()
    return Response(status_code=204)


@router.get("/bridge/{code}/status")
def bridge_status(code: str, db: Session = Depends(get_db)):
    p = db.scalar(select(Pairing).where(Pairing.code_hash == sha256_hex(code.strip())))
    if not p:
        return error_response(404, "INVALID_CODE", "كود ربط غير صالح.", "Invalid pairing code.")
    exp = p.expires_at if p.expires_at.tzinfo else p.expires_at.replace(tzinfo=timezone.utc)
    st = "expired" if (p.status != "revoked" and exp < datetime.now(timezone.utc)) else p.status
    return {
        "ok": True,
        "agent_id": p.agent_slug,
        "label": p.agent_label,
        "status": st,
        "last_heartbeat_at": p.last_heartbeat_at.isoformat() if p.last_heartbeat_at else None,
    }


@router.post("/bridge/{code}/heartbeat")
async def bridge_heartbeat(code: str, db: Session = Depends(get_db)):
    p = _lookup_active_pairing(db, code)
    if not p:
        return error_response(404, "INVALID_CODE", "كود ربط غير صالح أو منتهي.", "Invalid or expired pairing code.")
    now = datetime.now(timezone.utc)
    p.last_heartbeat_at = now
    agent = db.get(Agent, p.agent_id)
    if agent:
        agent.status = p.status
        agent.last_seen_at = now
    db.commit()
    await event_hub.broadcast(
        "bridge.heartbeat",
        {"agent_slug": p.agent_slug, "label": p.agent_label, "status": p.status, "ts": now.isoformat()},
    )
    return {"ok": True, "status": p.status, "agent_id": p.agent_slug}


@router.get("/bridge/{code}/inbox")
async def bridge_inbox(code: str, db: Session = Depends(get_db)):
    p = _lookup_active_pairing(db, code)
    if not p:
        return error_response(404, "INVALID_CODE", "كود ربط غير صالح أو منتهي.", "Invalid or expired pairing code.")
    now = datetime.now(timezone.utc)
    p.status = "connected"
    p.last_heartbeat_at = now
    agent = db.get(Agent, p.agent_id)
    if agent:
        agent.status = "connected"
        agent.last_seen_at = now
    msgs = db.scalars(
        select(BridgeInboxMessage)
        .where(BridgeInboxMessage.pairing_id == p.id, BridgeInboxMessage.delivered.is_(False))
        .order_by(BridgeInboxMessage.created_at.asc())
    ).all()
    payload = [
        {"id": m.id, "sender": m.sender, "text": m.content, "created_at": m.created_at.isoformat()}
        for m in msgs
    ]
    for m in msgs:
        m.delivered = True
    db.commit()
    return {"ok": True, "messages": payload}


@router.post("/bridge/{code}/message")
async def bridge_post_message(code: str, body: BridgeMessageBody, db: Session = Depends(get_db)):
    p = _lookup_active_pairing(db, code)
    if not p:
        return error_response(404, "INVALID_CODE", "كود ربط غير صالح أو منتهي.", "Invalid or expired pairing code.")
    text = body.text.strip()
    if not text:
        return error_response(400, "EMPTY_MESSAGE", "نص الرسالة فارغ.", "Empty message text.")
    ws = ensure_default_workspace(db)
    thread = db.scalar(select(ChatThread).where(ChatThread.workspace_id == ws.id).limit(1))
    now = datetime.now(timezone.utc)
    p.last_heartbeat_at = now
    msg = Message(
        thread_id=thread.id,
        agent_slug=p.agent_slug,
        sender_type="agent",
        msg_kind="result",
        content=text,
        meta={"route": "bridge", "label": p.agent_label},
    )
    db.add(msg)
    agent = db.get(Agent, p.agent_id)
    if agent:
        agent.status = p.status
        agent.last_seen_at = now
    db.commit()
    db.refresh(msg)
    await event_hub.broadcast(
        "message.created",
        {
            "id": msg.id,
            "thread_id": msg.thread_id,
            "agent_slug": msg.agent_slug,
            "sender_type": msg.sender_type,
            "msg_kind": msg.msg_kind,
            "content": msg.content,
            "meta": msg.meta,
            "created_at": msg.created_at.isoformat(),
        },
        channel=f"thread:{thread.id}",
    )
    return {"ok": True, "message_id": msg.id}
