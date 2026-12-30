# -*- coding: utf-8 -*-
"""[TEST-MOCK] TEST ONLY — خادم ASD وهمي للاختبار المحلي فقط. لا يُستدعى من مسار التشغيل الافتراضي."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def create_mock_asd_server(port=8767):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *_a):
            pass

        def _j(self, obj, code=200):
            b = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            if self.path == "/status":
                self._j(
                    {
                        "ok": True,
                        "mock": True,
                        "mode": "structural-dxf",
                        "registered": True,
                        "busy": False,
                        "version": "ASD TEST-MOCK",
                    }
                )
            else:
                self._j({"ok": False, "mock": True, "error": "not found"}, 404)

        def do_POST(self):
            ln = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(ln).decode("utf-8") or "{}")
            if self.path == "/build":
                import ezdxf, base64, tempfile
                from pathlib import Path

                with tempfile.TemporaryDirectory() as td:
                    path = Path(td) / "test.dxf"
                    path.write_bytes(base64.b64decode(body["dxf"]))
                    doc = ezdxf.readfile(path)
                    ids = {
                        e.get_attrib_text("ID")
                        for e in doc.modelspace().query("INSERT")
                    }
                    assert ids == {e["id"] for e in body["plan"]["elements"]}
                    assert self.headers["X-ERTH-Approval"] == "write"
                    self._j(
                        {
                            "ok": True,
                            "mock": True,
                            "results": [dict(id=i, status="ok") for i in ids],
                        }
                    )
            elif self.path == "/import_plan":
                results = [
                    {
                        "id": e.get("id"),
                        "status": "ok",
                        "note": f"TEST MOCK created {e.get('type')}",
                    }
                    for e in body.get("elements", [])
                ]
                self._j({"ok": True, "mock": True, "results": results})
            else:
                self._j({"ok": False, "mock": True, "error": "not found"}, 404)

    return ThreadingHTTPServer(("127.0.0.1", port), H)
