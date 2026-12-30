# -*- coding: utf-8 -*-
"""Seed default workspace, chat thread, and unified 12+16 agent catalog into DB."""
import sys
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db.models import Agent, ChatThread, Workspace

if str(settings.legacy_dir) not in sys.path:
    sys.path.insert(0, str(settings.legacy_dir))


def ensure_default_workspace(db: Session) -> Workspace:
    ws = db.scalar(select(Workspace).limit(1))
    if ws is None:
        ws = Workspace(name="ERTH Workspace", tunnel_url=settings.tunnel_url)
        db.add(ws)
        db.flush()

    thread = db.scalar(select(ChatThread).where(ChatThread.workspace_id == ws.id).limit(1))
    if thread is None:
        thread = ChatThread(workspace_id=ws.id, title="المحادثة الرئيسية", mode="router")
        db.add(thread)

    existing_slugs = set(
        db.scalars(select(Agent.slug).where(Agent.workspace_id == ws.id)).all()
    )

    from core.local_agents import CLOUD_COLORS, CLOUD_ONLY, CLI_AGENTS, LOCAL_COLORS

    for slug, label, note in CLOUD_ONLY:
        if slug not in existing_slugs:
            db.add(
                Agent(
                    workspace_id=ws.id,
                    slug=slug,
                    label=label,
                    role=note,
                    kind="cloud",
                    color=CLOUD_COLORS.get(slug, "#6366F1"),
                    status="idle",
                )
            )

    for slug, label, cmd, _args, note, _steps in CLI_AGENTS:
        if slug not in existing_slugs:
            db.add(
                Agent(
                    workspace_id=ws.id,
                    slug=slug,
                    label=label,
                    role=note,
                    kind="local_cli",
                    cli_command=cmd,
                    color=LOCAL_COLORS.get(slug, "#475569"),
                    status="idle",
                )
            )

    # Built-in engineering roles
    for slug, label, role, color in [
        ("planner", "المنسق الهندسي", "تنسيق المهام وتوزيعها بين الوكلاء", "#0EA5E9"),
        ("survey", "مهندس الحصر", "حصر الكميات BOQ من لوحات DXF/DWG", "#10B981"),
        ("review", "مهندس المراجعة", "مراجعة المخرجات والكميات والتسليح", "#F59E0B"),
    ]:
        if slug not in existing_slugs:
            db.add(
                Agent(
                    workspace_id=ws.id,
                    slug=slug,
                    label=label,
                    role=role,
                    kind="api",
                    color=color,
                    status="idle",
                )
            )

    db.commit()
    db.refresh(ws)
    return ws
