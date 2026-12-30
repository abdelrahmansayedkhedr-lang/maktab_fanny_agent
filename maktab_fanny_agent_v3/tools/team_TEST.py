"""Acceptance: isolated real HTTP numerical provider, real DXF and reports, Chromium."""

from pathlib import Path
import tempfile, threading, sys, shutil, json, zipfile, io
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core import team, providers, quantity_service
import webapp

with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tmp) / "captures"
    out.mkdir(parents=True, exist_ok=True)
    webapp.UPLOAD_DIR = tmp + "/uploads"
    webapp.OUT_DIR = tmp + "/out"
    webapp.workspace.ROOT = Path(tmp) / "bridge"
    providers.ASSIGN_PATH = tmp + "/assign.json"

    def serve(handler):
        h = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=h.serve_forever, daemon=True).start()
        return h, "http://127.0.0.1:" + str(h.server_port)

    service, url = serve(quantity_service.Handler)
    server, base = serve(webapp.Handler)
    b = pw.chromium.launch(executable_path=shutil.which("chromium"))
    p = b.new_page(viewport=dict(width=1660, height=1250), color_scheme="dark")
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.set_default_timeout(9000)

    def shot(name):
        p.evaluate("document.fonts.ready")
        p.screenshot(path=str(out / (name + ".png")))

    def post(path, body, approval=""):
        return p.request.post(
            base + "/api/" + path, data=body, headers={"X-ERTH-Approval": approval}
        )

    p.goto(base + "/?screen=first_agent")
    p.click("#erthSkipBottomBtn")
    p.set_input_files("#fileInput", ROOT / "demo_plan.dxf")
    p.wait_for_function("SIM_IDX===78")
    shot("plan")
    text = "حصر وتسعير اللوحة"
    assert post("chat", dict(text=text)).ok
    p.click("#managerBtn")
    expect(p.locator("#taskBoard header")).to_contain_text("فشل")
    assert not webapp.STATE["last_outputs"]
    p.wait_for_function(
        "document.querySelector('#chatBody').textContent.includes('التسليم متوقف')"
    )
    shot("unavailable")
    for r in team.ROLES:
        if r != "axes":
            assert post(
                "config/assign",
                dict(agent_id=r, provider="", webhook_url=url + "/estimate"),
            ).ok
    assert post("chat", dict(text=text)).status == 403
    p.click("#teamSettings")
    p.check('#teamDialog [name="all"]')
    p.click("#teamDialog button.btn-primary")
    expect(p.locator("#teamDialog")).to_have_count(0)
    p.once("dialog", lambda d: d.accept())
    p.fill("#chatInput", text)
    p.press("#chatInput", "Enter")
    expect(p.locator('[data-choice="approve"]')).to_be_visible()
    r = team.snapshot()
    assert len(r["tasks"]) == 10 and r["round"] == 2 and r["state"] == "approval", r[
        "state"
    ]
    assert not webapp.STATE["last_outputs"]
    assert all(t["status"] == "done" for t in r["tasks"])
    assert any(t["owner"] == "survey" and t["role"] == "axes" for t in r["tasks"])
    assert r["evidence"]["total"] == 469732.4
    assert post("manager/resolve", dict(id=r["id"], choice="approve")).status == 403
    p.wait_for_function(
        "document.querySelector('#chatBody').textContent.includes('هل تعتمد إحالة')"
    )
    shot("decision")
    p.locator("#chatBody").evaluate(
        "el=>el.scrollTop=Array.from(el.children).findLast(c=>c.textContent.includes('نقد ومقارنة')).offsetTop-el.offsetTop"
    )
    shot("review")
    p.click('[data-choice="approve"]')
    expect(p.locator("#taskBoard header")).to_contain_text("خلص")
    assert (
        post("manager/resolve", dict(id=r["id"], choice="approve"), "write").status
        == 400
    )
    for kind in ("word", "excel"):
        raw = p.request.get(base + "/download/" + kind).body()
        assert zipfile.is_zipfile(io.BytesIO(raw))
        (out / Path(webapp.STATE["last_outputs"][kind]).name).write_bytes(raw)
    p.wait_for_function(
        "document.querySelector('#chatBody').textContent.includes('تم تسليم الملفين')"
    )
    shot("delivery")
    (out / "trace.json").write_text(
        json.dumps(team.snapshot(), ensure_ascii=False, indent=2)
    )
    assert not errors, errors
    assert (
        sum(
            1
            for t in team.snapshot()["tasks"]
            for a in t["attempts"]
            if a.get("stage") == "delivery"
        )
        == 3
    )
    p.click("#teamSettings")
    p.once("dialog", lambda d: d.accept())
    p.click("#bindCalc")
    expect(p.locator("#teamDialog")).to_have_count(0)
    assert (
        providers.load_assignments()["agents"]["axes"]["provider"] == "quantity_local"
    )
    assert (
        providers.load_assignments()["agents"]["review"]["webhook_url"]
        == url + "/estimate"
    )
    p.once("dialog", lambda d: d.accept())
    p.fill("#chatInput", text)
    p.press("#chatInput", "Enter")
    expect(p.locator('[data-choice="approve"]')).to_be_visible()
    assert all(t["owner"] == t["role"] for t in team.snapshot()["tasks"])
    shot("full-team")
    (out / "full-team.json").write_text(
        json.dumps(team.snapshot(), ensure_ascii=False, indent=2)
    )
    p.click('[data-choice="cancel"]')
    expect(p.locator("#taskBoard header")).to_contain_text("ملغي")
    assert not errors, errors
    print("Managed BOQ, fallback, critique, approval and verified downloads passed")
    b.close()
    service.shutdown()
    server.shutdown()
