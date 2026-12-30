# -*- coding: utf-8 -*-
"""Agents catalog (12 cloud + 16 local real PATH detection) & custom agent CRUD."""
import re
import sys
from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.core.security import error_response
from app.db.models import Agent
from app.db.session import get_db
from app.services.bootstrap import ensure_default_workspace

if str(settings.legacy_dir) not in sys.path:
    sys.path.insert(0, str(settings.legacy_dir))

from core.local_agents import CLOUD_COLLAPSED_COUNT, LOCAL_COLLAPSED_COUNT, detect_cli_agents, get_cloud_catalog  # noqa: E402

router = APIRouter(prefix="/agents", tags=["agents"])


class CustomAgentCreate(BaseModel):
    label: str
    kind: str = "cloud"  # cloud | local_cli | api
    role: str = ""
    color: str = "#6366F1"
    provider_id: str = ""
    model_name: str = ""
    webhook_url: str = ""
    cli_command: str = ""


class AgentPatch(BaseModel):
    label: str | None = None
    role: str | None = None
    provider_id: str | None = None
    model_name: str | None = None
    webhook_url: str | None = None
    cli_command: str | None = None


def _slugify(label: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9]+", "_", label.strip().lower()).strip("_")
    return clean or "custom_agent"


def _serialize_agent(a: Agent) -> dict:
    return {
        "id": a.id,
        "slug": a.slug,
        "label": a.label,
        "role": a.role,
        "kind": a.kind,
        "color": a.color,
        "provider_id": a.provider_id,
        "model_name": a.model_name,
        "webhook_url": a.webhook_url,
        "cli_command": a.cli_command,
        "status": a.status,
        "is_custom": a.is_custom,
        "last_seen_at": a.last_seen_at.isoformat() if a.last_seen_at else None,
    }


@router.get("/catalog")
def get_catalog():
    return {
        "ok": True,
        "cloud_collapsed_count": CLOUD_COLLAPSED_COUNT,
        "local_collapsed_count": LOCAL_COLLAPSED_COUNT,
        "cloud": get_cloud_catalog(),
        "local": detect_cli_agents(),
    }


@router.get("")
def list_agents(db: Session = Depends(get_db)):
    ws = ensure_default_workspace(db)
    agents = db.scalars(
        select(Agent).where(Agent.workspace_id == ws.id).order_by(Agent.created_at.asc())
    ).all()
    return {"ok": True, "agents": [_serialize_agent(a) for a in agents]}


@router.post("/custom", status_code=201)
def create_custom_agent(body: CustomAgentCreate, db: Session = Depends(get_db)):
    label = body.label.strip()
    if not label:
        return error_response(400, "INVALID_LABEL", "اسم الوكيل مطلوب.", "Agent label is required.")
    if body.kind not in ("cloud", "local_cli", "api"):
        return error_response(400, "INVALID_KIND", "تصنيف الوكيل يجب أن يكون cloud أو local_cli أو api.", "Invalid agent kind.")
    ws = ensure_default_workspace(db)
    base_slug = _slugify(label)
    slug = base_slug
    idx = 2
    while db.scalar(select(Agent).where(Agent.workspace_id == ws.id, Agent.slug == slug)):
        slug = f"{base_slug}_{idx}"
        idx += 1
    agent = Agent(
        workspace_id=ws.id,
        slug=slug,
        label=label,
        role=body.role.strip(),
        kind=body.kind,
        color=body.color,
        provider_id=body.provider_id.strip(),
        model_name=body.model_name.strip(),
        webhook_url=body.webhook_url.strip(),
        cli_command=body.cli_command.strip(),
        is_custom=True,
    )
    db.add(agent)
    db.commit()
    db.refresh(agent)
    return {"ok": True, "agent": _serialize_agent(agent)}


@router.patch("/{agent_id}")
def update_agent(agent_id: str, body: AgentPatch, db: Session = Depends(get_db)):
    agent = db.get(Agent, agent_id)
    if not agent:
        return error_response(404, "AGENT_NOT_FOUND", "الوكيل غير موجود.", "Agent not found.")
    for field in ("label", "role", "provider_id", "model_name", "webhook_url", "cli_command"):
        val = getattr(body, field)
        if val is not None:
            setattr(agent, field, val.strip())
    db.commit()
    db.refresh(agent)
    return {"ok": True, "agent": _serialize_agent(agent)}


@router.delete("/{agent_id}", status_code=204)
def delete_agent(agent_id: str, db: Session = Depends(get_db)):
    agent = db.get(Agent, agent_id)
    if not agent:
        return error_response(404, "AGENT_NOT_FOUND", "الوكيل غير موجود.", "Agent not found.")
    if not agent.is_custom:
        return error_response(400, "CANNOT_DELETE_BUILTIN", "لا يمكن حذف الوكلاء الأساسيين.", "Cannot delete built-in agents.")
    db.delete(agent)
    db.commit()
    return Response(status_code=204)
