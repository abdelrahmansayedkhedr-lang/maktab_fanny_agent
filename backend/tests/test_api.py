# -*- coding: utf-8 -*-
"""End-to-end tests for ERTH v8 FastAPI backend."""
import sys
from pathlib import Path
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.db.models import ProviderKey  # noqa: E402
from sqlalchemy import select  # noqa: E402


def test_health_and_catalog():
    with TestClient(app) as client:
        r = client.get("/health")
        assert r.status_code == 200
        assert r.json()["ok"] is True

        cat = client.get("/api/v1/agents/catalog")
        assert cat.status_code == 200
        data = cat.json()
        assert len(data["cloud"]) == 12
        assert len(data["local"]) == 16
        assert data["cloud_collapsed_count"] == 4
        assert data["local_collapsed_count"] == 8


def test_auth_email_otp_flow():
    with TestClient(app) as client:
        r = client.post("/api/v1/auth/email/request", json={"email": "engineer@erth.local"})
        assert r.status_code == 200
        body = r.json()
        assert body["ok"] is True
        code = body["local_code"]
        assert len(code) == 6

        bad = client.post("/api/v1/auth/email/verify", json={"email": "engineer@erth.local", "code": "000000"})
        # Only assert error if random OTP wasn't literally 000000
        if code != "000000":
            assert bad.status_code == 400

        ok = client.post("/api/v1/auth/email/verify", json={"email": "engineer@erth.local", "code": code})
        assert ok.status_code == 200
        assert ok.json()["user"]["email"] == "engineer@erth.local"

        me = client.get("/api/v1/auth/me")
        assert me.status_code == 200
        assert me.json()["authenticated"] is True

        lo = client.post("/api/v1/auth/logout")
        assert lo.status_code == 200
        assert client.get("/api/v1/auth/me").json()["authenticated"] is False


def test_provider_key_is_encrypted_and_masked():
    secret = "sk-test-super-secret-9876"
    with TestClient(app) as client:
        r = client.put(
            "/api/v1/providers/openai",
            json={"api_key": secret, "default_model": "gpt-4o-mini"},
        )
        assert r.status_code == 200
        assert r.json()["encrypted_in_db"] is True
        assert r.json()["key_masked"] == "••••9876"
        assert secret not in r.text

        listing = client.get("/api/v1/providers")
        assert listing.status_code == 200
        assert secret not in listing.text
        openai_row = next(p for p in listing.json()["providers"] if p["id"] == "openai")
        assert openai_row["key_masked"] == "••••9876"

        with SessionLocal() as db:
            db_row = db.scalar(select(ProviderKey).where(ProviderKey.provider_id == "openai"))
            assert db_row is not None
            assert db_row.encrypted_api_key != secret
            assert secret not in db_row.encrypted_api_key


def test_custom_agent_arabic_crud():
    with TestClient(app) as client:
        c = client.post(
            "/api/v1/agents/custom",
            json={"label": "وكيل تسعير", "kind": "api", "role": "مراجعة الأسعار", "provider_id": "stub"},
        )
        assert c.status_code == 201
        agent = c.json()["agent"]
        assert agent["label"] == "وكيل تسعير"
        assert agent["is_custom"] is True

        p = client.patch(f"/api/v1/agents/{agent['id']}", json={"role": "مراجعة الأسعار والمناقصات"})
        assert p.status_code == 200
        assert p.json()["agent"]["role"] == "مراجعة الأسعار والمناقصات"

        d = client.delete(f"/api/v1/agents/{agent['id']}")
        assert d.status_code == 204


def test_bridge_pairing_heartbeat_inbox_and_reply():
    with TestClient(app) as client:
        # 1) Create pairing for Muse
        pr = client.post("/api/v1/pair", json={"agent_id": "muse", "label": "Muse"})
        assert pr.status_code == 200
        code = pr.json()["code"]
        assert pr.json()["status"] == "waiting"

        # 2) Heartbeat alone does not complete pairing
        hb = client.post(f"/bridge/{code}/heartbeat")
        assert hb.status_code == 200
        assert hb.json()["status"] == "waiting"

        # 3) Mention @muse in default chat thread
        threads = client.get("/api/v1/chat/threads").json()["threads"]
        thread_id = threads[0]["id"]
        send = client.post(
            f"/api/v1/chat/threads/{thread_id}/messages",
            json={"content": "@muse راجع جدول الكميات"},
        )
        assert send.status_code == 200
        assert any(d["route"] == "bridge_inbox" for d in send.json()["dispatched"])

        # 4) Muse polls inbox
        inbox = client.get(f"/bridge/{code}/inbox")
        assert inbox.status_code == 200
        assert client.get(f"/bridge/{code}/status").json()["status"] == "connected"
        msgs = inbox.json()["messages"]
        assert len(msgs) >= 1
        assert "@muse" in msgs[-1]["text"]

        # 5) Muse replies via bridge
        reply = client.post(f"/bridge/{code}/message", json={"text": "تمت مراجعة الجدول بنجاح من Muse"})
        assert reply.status_code == 200

        history = client.get(f"/api/v1/chat/threads/{thread_id}/messages").json()["messages"]
        assert any(m["agent_slug"] == "muse" and "Muse" in m["content"] for m in history)


def test_websocket_ping_pong():
    with TestClient(app) as client:
        with client.websocket_connect("/ws/events") as ws:
            welcome = ws.receive_json()
            assert welcome["event"] == "connected"
            ws.send_text("ping")
            pong = ws.receive_json()
            assert pong["event"] == "pong"
