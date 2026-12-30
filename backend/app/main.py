# -*- coding: utf-8 -*-
"""ERTH v8 FastAPI application entrypoint."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import agents, auth, bridge, chat, providers, ws
from app.config import settings
from app.db.session import SessionLocal, init_db
from app.services.bootstrap import ensure_default_workspace


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    with SessionLocal() as db:
        ensure_default_workspace(db)
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="ERTH v8 Multi-Agent Engineering Workspace API (DB-backed, Encrypted Vault, Real-time WebSocket).",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# REST v1 routers
app.include_router(auth.router, prefix=settings.api_prefix)
app.include_router(agents.router, prefix=settings.api_prefix)
app.include_router(providers.router, prefix=settings.api_prefix)
app.include_router(chat.router, prefix=settings.api_prefix)

# Bridge router exposes both /api/v1/pair and /bridge/{code}/*
app.include_router(bridge.router)

# WebSocket events
app.include_router(ws.router)


@app.get("/health", tags=["health"])
def health():
    return {
        "ok": True,
        "service": settings.app_name,
        "version": settings.app_version,
    }
