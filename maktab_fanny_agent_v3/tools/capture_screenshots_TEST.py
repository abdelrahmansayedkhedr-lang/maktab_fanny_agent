# -*- coding: utf-8 -*-
"""TEST ONLY — Captures real Playwright screenshots (Desktop 1280x800 & Mobile 390x844) of ERTH."""
import os
import sys
import threading
import time
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "screenshots")
os.makedirs(OUT, exist_ok=True)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import webapp
from playwright.sync_api import sync_playwright


def capture():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), webapp.Handler)
    port = srv.server_address[1]
    base = f"http://127.0.0.1:{port}"
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            for label, vp in [("desktop", {"width": 1280, "height": 800}), ("mobile", {"width": 390, "height": 844})]:
                ctx = browser.new_context(viewport=vp)
                page = ctx.new_page()
                page.goto(base, wait_until="networkidle")
                page.wait_for_timeout(500)
                # 1) Login screen
                page.screenshot(path=os.path.join(OUT, f"01_login_{label}.png"))

                # 2) Open Connect First Agent screen (collapsed 4+8) via real trigger
                page.evaluate("""() => {
                    document.getElementById('erthAuthScreen')?.classList.remove('open');
                    const btn = document.getElementById('erthHdrBtn') || [...document.querySelectorAll('button')].find(b => (b.textContent||'').includes('ربط وكيل'));
                    if (btn) btn.click();
                    else document.getElementById('erthFirstAgentScreen')?.classList.add('open');
                }""")
                page.wait_for_timeout(900)
                page.screenshot(path=os.path.join(OUT, f"02_first_agent_collapsed_{label}.png"))

                # 3) Expand both More buttons (12+16)
                page.evaluate("""() => {
                    document.querySelectorAll('.erth-more-btn').forEach(b => b.click());
                }""")
                page.wait_for_timeout(500)
                page.screenshot(path=os.path.join(OUT, f"03_first_agent_expanded_{label}.png"), full_page=True)

                # 4) Close onboarding -> main workspace
                page.evaluate("""() => {
                    document.getElementById('erthFirstAgentScreen')?.classList.remove('open');
                }""")
                page.wait_for_timeout(400)
                page.screenshot(path=os.path.join(OUT, f"04_workspace_{label}.png"))

                # 5) Connections & Models tab
                page.evaluate("""() => {
                    const btn = [...document.querySelectorAll('button, .tab')].find(el => (el.textContent||'').includes('الربط والنماذج'));
                    if (btn) btn.click();
                }""")
                page.wait_for_timeout(600)
                page.screenshot(path=os.path.join(OUT, f"05_connections_{label}.png"))
                ctx.close()
            browser.close()
    finally:
        srv.shutdown()
    print("Captured screenshots:", sorted(os.listdir(OUT)))


if __name__ == "__main__":
    capture()
