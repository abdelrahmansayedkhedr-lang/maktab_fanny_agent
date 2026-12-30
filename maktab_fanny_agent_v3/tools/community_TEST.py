"""Real browser and local HTTP sessions, no external providers."""

import tempfile, sys, threading, shutil
from pathlib import Path
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
import webapp
from core import auth
from core.element_plan import build_element_plan

with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
    webapp.workspace.ROOT = Path(tmp)
    webapp.UPLOAD_DIR = tmp
    webapp.OUT_DIR = tmp
    auth.SESSIONS_FILE = str(Path(tmp) / "sessions")
    auth._load_env_map = lambda: {}
    server = ThreadingHTTPServer(("127.0.0.1", 0), webapp.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:" + str(server.server_port)
    b = pw.chromium.launch(executable_path=shutil.which("chromium"))
    p = b.new_page(
        color_scheme="dark",
        viewport=dict(width=390, height=844),
        permissions=["clipboard-read", "clipboard-write"],
    )
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.set_default_timeout(6000)

    def shot(name):
        p.evaluate("document.fonts.ready")
        p.wait_for_timeout(180)
        p.screenshot(path=str(root / "screenshots" / ("community_" + name + ".png")))

    def click(k):
        p.locator('[data-do="' + k + '"]').first.click()

    p.goto(base)
    expect(p.locator("#erthAuthScreen")).to_be_visible()
    shot("login")
    p.fill("#erthEmailInput", "abdelrahman@example.test")
    p.click("#erthEmailSendBtn")
    p.fill("#erthCodeInput", p.inner_text("#erthEmailNotice b"))
    p.click("#erthVerifyBtn")
    expect(p.locator("#social")).to_be_visible()
    shot("home")
    expect(p.locator(".thread")).to_have_count(1)
    p.fill(".query input", "abdelrahman")
    expect(p.locator(".thread:visible")).to_have_count(1)
    click("tab:1")
    shot("contacts")
    click("tab:2")
    shot("profile")
    p.locator("#social .scroll").evaluate("el=>el.scrollTop=el.scrollHeight")
    shot("settings")
    click("set:lang")
    click("option:lang:1")
    expect(p.locator("html")).to_have_attribute("dir", "ltr")
    click("set:lang")
    click("option:lang:0")
    click("set:mode")
    click("option:mode:1")
    click("pair")
    expect(p.locator("[data-local-id]")).to_have_count(8)
    shot("catalog")
    p.click("#erthCloudMoreBtn")
    p.click("#erthLocalMoreBtn")
    p.locator("#erthFirstAgentScreen").evaluate("el=>el.scrollTop=0")
    shot("expanded")
    for aid in ("muse", "manus_cue", "codex", "wabi"):
        p.click(f'[data-cloud-id="{aid}"],[data-local-id="{aid}"]')
        expect(p.locator("#linkScreen")).to_be_visible()
        shot(aid)
        if aid == "codex":
            p.click("#copyURL")
            expect(p.locator("#deskStatus")).to_contain_text("تم نسخ")
            assert p.evaluate("navigator.clipboard.readText()") == base + "/download"
            p.click("#deskMail")
            expect(p.locator("#deskStatus")).to_contain_text("SMTP")
            p.click("#deskChange")
        else:
            p.click("#copyMessage")
            expect(p.locator("#sentMark")).to_have_text("✓")
            assert p.evaluate("navigator.clipboard.readText()") == p.input_value(
                "#linkMessage"
            )
            p.click("#changeAgent")
    p.click("#erthSkipBottomBtn")

    def other(email):
        token, _ = auth.create_session(email)
        return pw.request.new_context(
            base_url=base, extra_http_headers={"X-Erth-Session": token}
        )

    friend = other("friend@example.test")
    uid = friend.post("/api/people", data={}).json()["me"]["id"]
    click("tab:1")
    click("add")
    p.fill("[name=members]", uid)
    p.click("#peopleDialog form button")
    p.fill("[name=text]", "private note")
    p.click("#peopleDialog form button")
    expect(p.locator(".notes")).to_contain_text("private note")
    rid = friend.post("/api/people", data={}).json()["rooms"][0]["id"]
    assert (
        friend.post("/api/people", data={"room": rid}).json()["notes"][0]["body"]
        == "private note"
    )
    assert (
        other("third@example.test").post("/api/people", data={"room": rid}).status
        == 400
    )
    click("close")
    click("tab:0")
    assert not p.request.get(base + "/api/sim/events").json()["ok"]
    webapp.STATE["drawing"] = str(root / "demo_plan.dxf")
    scene = p.request.get(base + "/api/sim/events").json()
    assert [e["id"] for e in scene["elements"]] == [
        e["id"] for e in build_element_plan(webapp.STATE["drawing"])["elements"]
    ]
    group = friend.post(
        "/api/people",
        data={"action": "group", "members": "abdelrahman", "title": "مشروع الفندق"},
    ).json()
    assert group["room"].startswith("g")
    assert friend.post(
        "/api/people",
        data={"action": "send", "room": group["room"], "text": "اجتماع الفريق"},
    ).ok
    assert (
        p.request.post(base + "/api/people", data={"room": group["room"]}).json()[
            "notes"
        ][0]["body"]
        == "اجتماع الفريق"
    )
    webapp.emit("user", "user", "@survey احصر اللوحة التجريبية", to_agent="survey")
    webapp.run_office_tool(webapp.STATE["drawing"])
    p.set_viewport_size(dict(width=1720, height=960))
    p.reload()
    expect(p.locator("#social")).to_be_visible()
    click("office")
    p.wait_for_function("SIM_IDX===78")
    assert not p.locator("#agentRail,#mentionStrip,#demoPlan").count()
    p.click("#restartBtn")
    p.click("#playPauseBtn")
    n = p.evaluate("SIM_IDX")
    p.click("#stepBtn")
    assert p.evaluate("SIM_IDX") == n + 1
    p.click('[data-tab="facade"]')
    assert p.locator("#facadeSvg rect").count() == 27
    p.click('[data-tab="plan"]')
    p.fill("#chatInput", "شغل المحاكاة")
    p.press("#chatInput", "Enter")
    p.wait_for_function("SIM_PLAYING")
    p.wait_for_function("SIM_IDX===78", timeout=13000)
    shot("desktop")
    assert not errors, errors
    print("Community, OTP, clipboard, inbox privacy and manifest passed")
    b.close()
    server.shutdown()
