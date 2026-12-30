# -*- coding: utf-8 -*-
"""TEST ONLY — سكريبت اختبارات القبول (2–6 و8) لمنصة ERTH."""
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def http_req(url, method="GET", data=None, headers=None):
    hdrs = dict(headers or {})
    body = None
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=body, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            raw = r.read().decode("utf-8", "ignore")
            try:
                return r.status, json.loads(raw), dict(r.headers)
            except Exception:
                return r.status, raw, dict(r.headers)
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "ignore")
        try:
            return e.code, json.loads(raw), dict(e.headers)
        except Exception:
            return e.code, raw, dict(e.headers)


def run_all():
    results = {}

    # --- Test 2: No API key -> exact Arabic error, no fabricated reply ---
    from core.providers import NO_PROVIDER_ERROR, build_providers
    from webapp import ask_provider
    # Force empty env for this check
    provs = build_providers({})
    assert "stub" not in provs, "Stub must not exist in build_providers!"
    try:
        ask_provider({"id": "planner", "label": "المشرف العام", "provider": ""}, "اختبار")
        results["test2_no_key_error"] = {"ok": False, "detail": "Did not raise error!"}
    except RuntimeError as e:
        ok = NO_PROVIDER_ERROR in str(e)
        results["test2_no_key_error"] = {"ok": ok, "message": str(e)}

    # --- Test 3: Provider protocol test against local TEST mock server ---
    from tools.mock_providers_server_TEST import create_mock_provider_server
    from core.providers import GeminiProvider, OpenAICompatProvider, ProviderError
    srv = create_mock_provider_server(port=0, valid_key="TEST_VALID_KEY")
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        base = f"http://127.0.0.1:{port}"
        gem_ok = GeminiProvider("TEST_VALID_KEY", "gemini-2.0-flash", base_url=base).chat([{"role": "user", "content": "hi"}])
        oai_ok = OpenAICompatProvider("openai", "OpenAI", f"{base}/v1", "TEST_VALID_KEY", "gpt-4o-mini").chat([{"role": "user", "content": "hi"}])
        err_401 = ""
        try:
            OpenAICompatProvider("openai", "OpenAI", f"{base}/v1", "BAD_KEY", "gpt-4o-mini").chat([{"role": "user", "content": "hi"}])
        except ProviderError as e:
            err_401 = f"{e.error_code}: {e}"
        results["test3_provider_protocol_local_TEST"] = {
            "ok": (gem_ok == "TEST-OK-GEMINI" and oai_ok == "TEST-OK-OPENAI" and "AUTH_401" in err_401),
            "gemini": gem_ok,
            "openai_compat": oai_ok,
            "error_401": err_401,
            "note": "اختبار بروتوكول محلي فقط — ليس مكالمة حية مع خوادم المزودين",
        }
    finally:
        srv.shutdown()

    # --- Test 5: Real PATH detection for 16 local agents ---
    from core.local_agents import detect_cli_agents, get_cloud_catalog
    local_16 = detect_cli_agents()
    cloud_12 = get_cloud_catalog()
    results["test5_catalog_and_path"] = {
        "ok": len(cloud_12) == 12 and len(local_16) == 16,
        "cloud_count": len(cloud_12),
        "local_count": len(local_16),
        "installed_local": [a["label"] for a in local_16 if a["installed"]],
        "not_installed_count": sum(1 for a in local_16 if not a["installed"]),
    }

    # --- Start live webapp server for tests 4, 6, 8 ---
    import webapp
    from http.server import ThreadingHTTPServer
    webapp.LAN_TOKEN = "TEST_LAN_TOK_9988"
    web_srv = ThreadingHTTPServer(("0.0.0.0", 0), webapp.Handler)
    wport = web_srv.server_address[1]
    wt = threading.Thread(target=web_srv.serve_forever, daemon=True)
    wt.start()
    try:
        wbase = f"http://127.0.0.1:{wport}"

        # --- Test 4: Live Bridge cycle for Muse (agent_id & agent) + custom Arabic agent ---
        st1, p1, _ = http_req(f"{wbase}/api/pair", "POST", {"agent_id": "muse", "label": "Muse"})
        code = p1["code"]
        st_hb, hb, _ = http_req(f"{wbase}/bridge/{code}/heartbeat", "POST", {})
        st_msg, _, _ = http_req(f"{wbase}/bridge/{code}/message", "POST", {"text": "رد تجريبي من اختبار جسر Muse"})
        st_pair2, p2, _ = http_req(f"{wbase}/api/pair", "POST", {"agent": "custom_ar_test", "label": "وكيل مراجعة عربي"})
        c2 = p2["code"]
        st_hb2, _, _ = http_req(f"{wbase}/bridge/{c2}/heartbeat", "POST", {})
        results["test4_bridge_live"] = {
            "ok": (st1 == 200 and st_hb == 200 and hb.get("ok") and st_msg == 200 and st_pair2 == 200 and st_hb2 == 200),
            "muse_code_created": bool(code),
            "arabic_agent_code_created": bool(c2),
        }

        # --- Test 6: Email OTP (valid + invalid) + Google status ---
        st_req, er, _ = http_req(f"{wbase}/api/auth/email/request", "POST", {"email": "verify@erth.local"})
        otp = er.get("local_code", "")
        st_bad, bad, _ = http_req(f"{wbase}/api/auth/email/verify", "POST", {"email": "verify@erth.local", "code": "000000" if otp != "000000" else "999999"})
        st_ok, okv, _ = http_req(f"{wbase}/api/auth/email/verify", "POST", {"email": "verify@erth.local", "code": otp})
        st_g, gres, _ = http_req(f"{wbase}/api/auth/google/status", "GET")
        results["test6_auth"] = {
            "ok": (st_req == 200 and st_bad == 400 and st_ok == 200 and st_g == 200 and not gres.get("configured")),
            "smtp_sent": er.get("smtp_sent"),
            "invalid_code_status": st_bad,
            "valid_code_status": st_ok,
            "google_configured": gres.get("configured"),
        }

        # --- Test 8: LAN Protection ---
        # localhost without token -> 200
        st_local, _, _ = http_req(f"http://127.0.0.1:{wport}/api/state", "GET")
        # simulate LAN IP via non-localhost Host header (same logic check)
        lan_ip = webapp._get_lan_ip()
        st_lan_no_tok, _, _ = http_req(f"http://{lan_ip}:{wport}/api/state", "GET")
        st_lan_tok, _, _ = http_req(f"http://{lan_ip}:{wport}/api/state", "GET", headers={"X-Access-Token": webapp.LAN_TOKEN})
        results["test8_lan_protection"] = {
            "ok": (st_local == 200 and st_lan_no_tok == 401 and st_lan_tok == 200),
            "localhost_no_token": st_local,
            "lan_no_token": st_lan_no_tok,
            "lan_with_token": st_lan_tok,
            "lan_ip": lan_ip,
        }
    finally:
        web_srv.shutdown()

    print(json.dumps(results, ensure_ascii=False, indent=2))
    all_ok = all(v.get("ok") for v in results.values())
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    run_all()
