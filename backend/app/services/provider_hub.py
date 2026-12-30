# -*- coding: utf-8 -*-
"""Database-backed LLM Provider Hub reusing core/providers.py adapters with Fernet vault."""
import sys
import time
from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.core.vault import decrypt_secret, encrypt_secret, mask_secret
from app.db.models import ProviderKey

if str(settings.legacy_dir) not in sys.path:
    sys.path.insert(0, str(settings.legacy_dir))

from core.providers import PROVIDER_CATALOG, build_providers, load_env  # noqa: E402


def _merged_env(db: Session, workspace_id: str) -> dict[str, str]:
    """Merge OS/.env fallback with DB-encrypted provider keys (DB takes precedence)."""
    env = load_env()
    rows = db.scalars(select(ProviderKey).where(ProviderKey.workspace_id == workspace_id)).all()
    spec_by_id = {s["id"]: s for s in PROVIDER_CATALOG}
    for row in rows:
        spec = spec_by_id.get(row.provider_id)
        if not spec:
            continue
        if spec.get("key_env") and row.encrypted_api_key:
            dec = decrypt_secret(row.encrypted_api_key)
            if dec:
                env[spec["key_env"]] = dec
        if spec.get("base_env") and row.base_url:
            env[spec["base_env"]] = row.base_url
        if spec.get("model_env") and row.default_model:
            env[spec["model_env"]] = row.default_model
    return env


def list_provider_statuses(db: Session, workspace_id: str) -> list[dict]:
    env = _merged_env(db, workspace_id)
    provs = build_providers(env)
    rows = {
        r.provider_id: r
        for r in db.scalars(select(ProviderKey).where(ProviderKey.workspace_id == workspace_id)).all()
    }
    out = []
    for spec in PROVIDER_CATALOG:
        pid = spec["id"]
        p = provs.get(pid)
        key_val = env.get(spec["key_env"], "") if spec["key_env"] else ""
        row = rows.get(pid)
        out.append({
            "id": pid,
            "label": spec["label"],
            "kind": spec["kind"],
            "note": spec["note"],
            "has_key": bool(key_val),
            "key_masked": mask_secret(key_val),
            "model": env.get(spec["model_env"], spec["default_model"]) if spec["model_env"] else spec["default_model"],
            "base_url": env.get(spec["base_env"], spec["default_base"]) if spec["base_env"] else spec["default_base"],
            "available": bool(p and p.available()),
            "is_stub": bool(p and getattr(p, "is_stub", False)),
            "encrypted_in_db": bool(row and row.encrypted_api_key),
            "last_tested_at": row.last_tested_at.isoformat() if row and row.last_tested_at else None,
            "is_valid": bool(row.is_valid) if row else False,
        })
    return out


def upsert_provider_key(
    db: Session,
    workspace_id: str,
    provider_id: str,
    api_key: str | None = None,
    base_url: str | None = None,
    default_model: str | None = None,
) -> ProviderKey:
    row = db.scalar(
        select(ProviderKey).where(
            ProviderKey.workspace_id == workspace_id,
            ProviderKey.provider_id == provider_id,
        )
    )
    if row is None:
        row = ProviderKey(workspace_id=workspace_id, provider_id=provider_id)
        db.add(row)
    if api_key is not None and api_key != "":
        row.encrypted_api_key = encrypt_secret(api_key)
        row.key_last4 = api_key[-4:] if len(api_key) >= 4 else ""
    if base_url is not None:
        row.base_url = base_url.strip()
    if default_model is not None:
        row.default_model = default_model.strip()
    db.commit()
    db.refresh(row)
    return row


def get_provider_instance(db: Session, workspace_id: str, provider_id: str):
    env = _merged_env(db, workspace_id)
    return build_providers(env).get(provider_id)


def test_provider_connection(
    db: Session, workspace_id: str, provider_id: str, model_override: str | None = None
) -> dict:
    p = get_provider_instance(db, workspace_id, provider_id)
    if not p:
        return {"ok": False, "error": f"مزود غير معروف: {provider_id}"}
    if not p.available():
        return {"ok": False, "error": f"المزود {p.label} غير مضبوط بعد (أضف API Key أو Base URL)."}
    t0 = time.time()
    try:
        reply = p.chat(
            [{"role": "user", "content": "قل: متصل بنجاح فقط"}],
            system="أجب بجملة قصيرة جدًا بالعربية.",
            model_override=model_override,
        )
        ms = int((time.time() - t0) * 1000)
        row = db.scalar(
            select(ProviderKey).where(
                ProviderKey.workspace_id == workspace_id,
                ProviderKey.provider_id == provider_id,
            )
        )
        if row:
            row.is_valid = True
            row.last_tested_at = datetime.now(timezone.utc)
            db.commit()
        return {
            "ok": True,
            "latency_ms": ms,
            "reply": str(reply)[:200],
            "is_stub": bool(getattr(p, "is_stub", False)),
        }
    except Exception as exc:
        ms = int((time.time() - t0) * 1000)
        row = db.scalar(
            select(ProviderKey).where(
                ProviderKey.workspace_id == workspace_id,
                ProviderKey.provider_id == provider_id,
            )
        )
        if row:
            row.is_valid = False
            row.last_tested_at = datetime.now(timezone.utc)
            db.commit()
        return {"ok": False, "latency_ms": ms, "error": str(exc)}
