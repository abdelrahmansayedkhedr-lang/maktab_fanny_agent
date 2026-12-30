"""TEST only. Run with Playwright, Chromium and the APK path as argument."""

import json
import shutil
import sys
import tempfile
import threading
import zipfile
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import webapp
from monitoring import store


def serve(handler):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_port}/"


def catalog(p):
    expect(p.locator("[data-cloud-id]")).to_have_count(4)
    expect(p.locator("[data-local-id]")).to_have_count(8)
    p.click("#erthCloudMoreBtn")
    p.click("#erthLocalMoreBtn")
    expect(p.locator("[data-cloud-id]")).to_have_count(12)
    expect(p.locator("[data-local-id]")).to_have_count(16)


with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
    store.ROOT = Path(tmp) / "index"
    webapp.workspace.ROOT = Path(tmp) / "bridge"
    with zipfile.ZipFile(sys.argv[1]) as z:
        for n in z.namelist():
            if n.startswith("assets/public/"):
                z.extract(n, tmp)
    offline = serve(
        partial(SimpleHTTPRequestHandler, directory=Path(tmp) / "assets/public")
    )
    live = serve(webapp.Handler)
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
    for name, w, h in [("desktop", 1280, 800), ("mobile", 390, 844)]:
        p = browser.new_page(viewport=dict(width=w, height=h))
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.set_default_timeout(5000)

        def capture(key):
            p.evaluate("document.fonts.ready")
            p.screenshot(path=str(ROOT / "screenshots" / f"{key}_{name}.png"))

        p.goto(offline)
        expect(p.locator("#erthAuthScreen")).to_be_visible()
        capture("apk_assets_login")
        p.get_by_text("معاينة ملف محلي").click()
        from core.element_plan import build_element_plan

        plan = build_element_plan(str(ROOT / "demo_plan.dxf"))
        p.locator("#manifestFile").set_input_files(
            dict(
                name="model_manifest.json",
                mimeType="application/json",
                buffer=json.dumps(plan).encode(),
            )
        )
        expect(p.locator("#info")).to_contain_text("WA0001")
        p.locator("#progress").evaluate(
            "el=>{el.value=78;el.dispatchEvent(new Event('input'))}"
        )
        expect(p.locator("#info")).to_contain_text("R0045")
        capture("apk_assets_manifest")
        p.click("#viewer button")
        p.get_by_text("استعراض الوكلاء على الجهاز").click()
        expect(p.locator("[data-cloud-id]")).to_have_count(4)
        capture("apk_assets_catalog")
        catalog(p)
        p.click('[data-cloud-id="instinct"]')
        expect(p.locator("#connect")).to_be_visible()
        p.goto(live + "?screen=first_agent")
        catalog(p)
        p.click("#erthSkipBottomBtn")
        p.wait_for_function(
            "document.querySelector('#planCanvas').toDataURL().length>1500"
        )
        capture("workspace")
        p.click("#openKnowledge")

        def item(key):
            return p.locator(f'#knowledge [data-id="{key}"]')

        item("project").fill("مشروع النخيل " + name)
        item("discipline").fill("إنشائي")
        item("level").fill("الأرضي")
        item("upload").set_input_files(
            dict(
                name="المواصفات.txt",
                mimeType="text/plain",
                buffer="بند ٣ · مقاومة الخرسانة للأعمدة 35 MPa".encode(),
            )
        )
        expect(item("notice")).to_contain_text("تمت الفهرسة")
        item("query").fill("concrete strength")
        item("submit").click()
        expect(item("results")).to_contain_text("35 MPa")
        expect(item("results")).to_contain_text("سطر 1")
        p.evaluate("document.fonts.ready")
        p.screenshot(path=str(ROOT / "screenshots" / f"rag_{name}.png"))
        item("monitor").locator("summary").click()
        expect(item("runs")).to_contain_text("verify")
        item("runs").scroll_into_view_if_needed()
        capture("monitor")
        item("version").select_option("v1")
        item("apply").click()
        expect(item("notice")).to_contain_text("v1")
        item("query").fill("سعر النحاس")
        item("submit").click()
        expect(item("notice")).to_contain_text("لا توجد معلومة")
        item("close").click()
        p.fill("#chatInput", "/rag مشروع النخيل " + name + " | concrete strength")
        p.press("#chatInput", "Enter")
        expect(p.locator("#chatBody")).to_contain_text("35 MPa")
        assert not errors, errors
        print(name, "OK")
        p.close()
    browser.close()
