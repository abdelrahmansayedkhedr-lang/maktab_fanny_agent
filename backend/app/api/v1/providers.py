# -*- coding: utf-8 -*-
"""LLM Provider keys management (encrypted in DB via Fernet) and live connection testing."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.security import error_response
from app.db.session import get_db
from app.services.bootstrap import ensure_default_workspace
from app.services.provider_hub import list_provider_statuses, test_provider_connection, upsert_provider_key

router = APIRouter(prefix="/providers", tags=["providers"])


class ProviderUpdateBody(BaseModel):
    api_key: str | None = None
    base_url: str | None = None
    default_model: str | None = None


class ProviderTestBody(BaseModel):
    model: str | None = None


@router.get("")
def get_providers(db: Session = Depends(get_db)):
    ws = ensure_default_workspace(db)
    return {"ok": True, "providers": list_provider_statuses(db, ws.id)}


@router.put("/{provider_id}")
def save_provider(provider_id: str, body: ProviderUpdateBody, db: Session = Depends(get_db)):
    ws = ensure_default_workspace(db)
    known = {p["id"] for p in list_provider_statuses(db, ws.id)}
    if provider_id not in known:
        return error_response(404, "PROVIDER_NOT_FOUND", f"مزود غير معروف: {provider_id}", f"Unknown provider: {provider_id}")
    row = upsert_provider_key(
        db,
        ws.id,
        provider_id,
        api_key=body.api_key,
        base_url=body.base_url,
        default_model=body.default_model,
    )
    return {
        "ok": True,
        "provider_id": row.provider_id,
        "has_key": bool(row.encrypted_api_key),
        "key_masked": f"••••{row.key_last4}" if row.key_last4 else "",
        "base_url": row.base_url,
        "default_model": row.default_model,
        "encrypted_in_db": bool(row.encrypted_api_key),
    }


@router.post("/{provider_id}/test")
def test_provider(provider_id: str, body: ProviderTestBody | None = None, db: Session = Depends(get_db)):
    ws = ensure_default_workspace(db)
    model = body.model if body else None
    return test_provider_connection(db, ws.id, provider_id, model_override=model)
