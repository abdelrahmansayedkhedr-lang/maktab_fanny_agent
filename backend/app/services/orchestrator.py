# -*- coding: utf-8 -*-
"""Agent Orchestrator: parses @mentions and routes to API, CLI, Webhook, or Bridge Inbox."""
import asyncio
import re
import sys
from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.core.events import event_hub
from app.db.models import Agent, BridgeInboxMessage, Message, Pairing
from app.services.provider_hub import get_provider_instance

if str(settings.legacy_dir) not in sys.path:
    sys.path.insert(0, str(settings.legacy_dir))

MENTION_RE = re.compile(r"@([A-Za-z0-9_\-]+)")


def extract_mentions(text: str, explicit: list[str] | None = None) -> list[str]:
    found = [m.lower() for m in MENTION_RE.findall(text or "")]
    if explicit:
        found.extend(x.strip().lstrip("@").lower() for x in explicit if x.strip())
    seen: set[str] = set()
    ordered: list[str] = []
    for slug in found:
        if slug not in seen:
            seen.add(slug)
            ordered.append(slug)
    return ordered


async def _set_agent_status(db: Session, agent: Agent, status: str) -> None:
    agent.status = status
    db.commit()
    await event_hub.broadcast(
        "agent.status",
        {"slug": agent.slug, "label": agent.label, "status": status},
    )


async def _save_and_broadcast_message(
    db: Session,
    thread_id: str,
    agent_slug: str,
    sender_type: str,
    msg_kind: str,
    content: str,
    meta: dict | None = None,
) -> Message:
    msg = Message(
        thread_id=thread_id,
        agent_slug=agent_slug,
        sender_type=sender_type,
        msg_kind=msg_kind,
        content=content,
        meta=meta or {},
    )
    db.add(msg)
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
        channel=f"thread:{thread_id}",
    )
    return msg


async def route_message(
    db: Session,
    workspace_id: str,
    thread_id: str,
    user_text: str,
    default_provider: str = "",
    explicit_mentions: list[str] | None = None,
) -> list[dict]:
    """Routes a user message to each mentioned agent (or 'planner' by default)."""
    mentions = extract_mentions(user_text, explicit_mentions)
    if not mentions:
        mentions = ["planner"]

    dispatched: list[dict] = []
    now = datetime.now(timezone.utc)

    for slug in mentions:
        agent = db.scalar(
            select(Agent).where(Agent.workspace_id == workspace_id, Agent.slug == slug)
        )
        if not agent:
            continue

        # 1) Check for active bridge pairing first (cloud / external agents)
        pairing = db.scalar(
            select(Pairing)
            .where(
                Pairing.agent_id == agent.id,
                Pairing.status.in_(["waiting", "connected"]),
                Pairing.expires_at > now,
            )
            .order_by(Pairing.created_at.desc())
            .limit(1)
        )
        if pairing:
            inbox_item = BridgeInboxMessage(
                pairing_id=pairing.id,
                sender="user",
                content=user_text,
            )
            db.add(inbox_item)
            db.commit()
            await _save_and_broadcast_message(
                db,
                thread_id,
                agent.slug,
                "system",
                "system",
                f"تم وضع الرسالة في صندوق وارد الجسر للوكيل {agent.label} (ستصله عند أول poll).",
                {"pairing_status": pairing.status},
            )
            dispatched.append({"agent": agent.slug, "route": "bridge_inbox", "status": pairing.status})
            continue

        # 2) Webhook agent
        if agent.webhook_url:
            await _set_agent_status(db, agent, "working")
            try:
                from core.local_agents import call_webhook_agent
                reply = await asyncio.to_thread(
                    call_webhook_agent,
                    agent.webhook_url,
                    {"agent": agent.slug, "message": user_text, "thread_id": thread_id},
                )
                await _save_and_broadcast_message(db, thread_id, agent.slug, "agent", "result", reply, {"route": "webhook"})
                await _set_agent_status(db, agent, "done")
                dispatched.append({"agent": agent.slug, "route": "webhook", "status": "done"})
            except Exception as exc:
                await _save_and_broadcast_message(db, thread_id, agent.slug, "system", "result", f"خطأ Webhook ({agent.label}): {exc}")
                await _set_agent_status(db, agent, "error")
                dispatched.append({"agent": agent.slug, "route": "webhook", "status": "error", "error": str(exc)})
            continue

        # 3) Local CLI agent
        if agent.kind == "local_cli":
            await _set_agent_status(db, agent, "working")
            try:
                from core.local_agents import run_cli_agent
                reply = await asyncio.to_thread(run_cli_agent, agent.slug, user_text, 120)
                await _save_and_broadcast_message(db, thread_id, agent.slug, "agent", "result", reply, {"route": "local_cli"})
                await _set_agent_status(db, agent, "done")
                dispatched.append({"agent": agent.slug, "route": "local_cli", "status": "done"})
            except Exception as exc:
                await _save_and_broadcast_message(db, thread_id, agent.slug, "system", "result", f"{exc}")
                await _set_agent_status(db, agent, "error")
                dispatched.append({"agent": agent.slug, "route": "local_cli", "status": "error", "error": str(exc)})
            continue

        # 4) LLM API Provider
        prov_id = agent.provider_id or default_provider
        if prov_id:
            prov = get_provider_instance(db, workspace_id, prov_id)
            if prov and prov.available():
                await _set_agent_status(db, agent, "working")
                try:
                    sys_prompt = f"أنت {agent.label} ({agent.role}). أجب بالعربية بوضوح ودقة هندسية."
                    reply = await asyncio.to_thread(
                        prov.chat,
                        [{"role": "user", "content": user_text}],
                        sys_prompt,
                        agent.model_name or None,
                    )
                    await _save_and_broadcast_message(
                        db,
                        thread_id,
                        agent.slug,
                        "agent",
                        "result",
                        reply,
                        {"route": "provider", "provider": prov_id, "is_stub": bool(getattr(prov, "is_stub", False))},
                    )
                    await _set_agent_status(db, agent, "done")
                    dispatched.append({"agent": agent.slug, "route": f"provider:{prov_id}", "status": "done"})
                except Exception as exc:
                    await _save_and_broadcast_message(db, thread_id, agent.slug, "system", "result", f"خطأ المزود ({prov_id}): {exc}")
                    await _set_agent_status(db, agent, "error")
                    dispatched.append({"agent": agent.slug, "route": f"provider:{prov_id}", "status": "error", "error": str(exc)})
                continue

        # Honest fallback when agent is not connected yet
        await _save_and_broadcast_message(
            db,
            thread_id,
            agent.slug,
            "system",
            "system",
            f"الوكيل «{agent.label}» غير مربوط بعد (اربطه بمفتاح API أو كود جسر أو Webhook للرد الفعلي).",
            {"route": "unconnected"},
        )
        dispatched.append({"agent": agent.slug, "route": "unconnected", "status": "idle"})

    return dispatched
