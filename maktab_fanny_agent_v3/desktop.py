"""Windows companion. The local HTTP server belongs to the tray process."""

import os
from pathlib import Path
import subprocess
import threading
import webbrowser
from http.server import ThreadingHTTPServer

import pystray
from PIL import Image
import webapp

root = Path(__file__).resolve().parent
webapp.restore_bridge_history()
server = ThreadingHTTPServer(("127.0.0.1", 8765), webapp.Handler)
url = "http://127.0.0.1:8765/?screen=home"
stopping = threading.Event()


def launch():
    for env in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
        edge = Path(os.environ.get(env, "")) / "Microsoft/Edge/Application/msedge.exe"
        if edge.is_file() and edge.is_absolute():
            subprocess.Popen([str(edge), "--app=" + url, "--window-size=1550,940"])
            return
    webbrowser.open(url)


def quit_app(icon):
    stopping.set()
    server.shutdown()
    icon.stop()


def watch(icon):
    icon.visible = True
    launch()
    cursor = webapp.STATE["seq"]
    while not stopping.wait(2):
        with webapp.STATE["lock"]:
            messages = webapp.STATE["messages"][-100:]
        for msg in messages:
            if msg["id"] > cursor and ("@" in msg["text"] or msg["to_agent"]):
                icon.notify("رسالة أو تسليم جديد من " + msg["agent"], "ERTH")
            cursor = max(cursor, msg["id"])


threading.Thread(target=server.serve_forever, daemon=True).start()
pystray.Icon(
    "ERTH",
    Image.open(root / "static/icon-192.png"),
    "ERTH",
    menu=pystray.Menu(
        pystray.MenuItem("فتح ERTH", launch, default=True),
        pystray.MenuItem("خروج", quit_app),
    ),
).run(setup=watch)
