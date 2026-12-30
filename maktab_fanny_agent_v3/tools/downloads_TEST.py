"""TEST only: isolated outputs, local LAN, real live downloads."""

import base64
import json
import os
import secrets
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import webapp
from core.exports import EXPORTERS


def check():
    token = secrets.token_hex(24)
    webapp.LAN_TOKEN = token
    with (
        tempfile.TemporaryDirectory() as tmp,
        ThreadingHTTPServer(("0.0.0.0", 0), webapp.Handler) as server,
    ):
        webapp.OUT_DIR = tmp
        webapp.UPLOAD_DIR = str(Path(tmp) / "uploads")
        webapp.workspace.ROOT = Path(tmp) / "bridge"
        threading.Thread(target=server.serve_forever, daemon=True).start()
        ip = webapp._get_lan_ip()
        assert ip != "127.0.0.1"
        os.environ["no_proxy"] = (
            os.environ.get("no_proxy", "localhost,127.0.0.1") + "," + ip
        )
        local = f"http://127.0.0.1:{server.server_port}"
        network = f"http://{ip}:{server.server_port}"

        def request(path, body=None, base=local, headers=None):
            req = urllib.request.Request(
                base + path,
                json.dumps(body).encode() if body is not None else None,
                headers or {},
            )
            try:
                with urllib.request.urlopen(req, timeout=8) as res:
                    return res.status, res.read()
            except urllib.error.HTTPError as e:
                return e.code, b""

        assert request("/api/state")[0] == 200
        for path in ("/", "/api/state", "/download/model"):
            assert request(path, base=network)[0] == 401
        for suffix in ("?token=", "?t="):
            assert request("/api/state" + suffix + token, base=network)[0] == 200
        assert request("/api/revit/build", {})[0] == 403
        assert request("/api/runfile", {})[0] == 400
        assert request("/api/demo", {})[0] == 200

        def wait(kind):
            for _ in range(300):
                state = json.loads(request("/api/state")[1])
                if kind in (state["outputs"] or {}):
                    return state
                if state["status"].get("survey") == "error":
                    raise AssertionError(state["messages"][-1]["text"])
                time.sleep(0.1)
            raise AssertionError(kind)

        state = wait("word")
        assert any(
            "100.0" in m["text"] and "469732.4" in m["text"] for m in state["messages"]
        )
        for kind in (*EXPORTERS, "revit_pkg"):
            assert request("/api/export", {"kind": kind})[0] == 200
            wait(kind)
        assert request("/api/rft/prepare", {})[0] == 200
        assert request("/api/rft/export_bbs", {})[0] == 200
        for kind in (*EXPORTERS, "revit_pkg", "manifest", "bbs", "rft_revit", "word", "excel"):
            path = "/download/" + kind
            assert request(path, base=network)[0] == 401
            status, raw = request(path, base=network, headers={"X-Access-Token": token})
            assert status == 200 and len(raw) > 100
            print(kind, len(raw))
        assert (
            request(
                "/api/upload",
                dict(
                    name="project.dxf",
                    data_base64=base64.b64encode(
                        (ROOT / "demo_plan.dxf").read_bytes()
                    ).decode(),
                ),
            )[0]
            == 200
        )
        assert webapp._recent_cad_files()[-1].endswith("project.dxf")
        assert request("/download/model")[0] == 404
        server.shutdown()


if __name__ == "__main__":
    check()
