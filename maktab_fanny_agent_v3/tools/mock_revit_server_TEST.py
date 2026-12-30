# -*- coding: utf-8 -*-
"""[TEST-MOCK] TEST ONLY — خادم Revit وهمي للاختبار المحلي فقط. لا يُستدعى من مسار التشغيل الافتراضي."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def create_mock_revit_server(port=8766):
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
                self._j({"ok": True, "mock": True, "revit_version": "TEST-MOCK", "document": "Test.rvt", "busy": False})
            else:
                self._j({"ok": False, "mock": True, "error": "not found"}, 404)

        def do_POST(self):
            ln = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(ln).decode("utf-8") or "{}")
            if self.path == "/build":
                plan = body.get("plan") or body
                results = [{"id": el.get("id"), "status": "ok", "note": f"TEST MOCK created {el.get('type')}"} for el in plan.get("elements", [])]
                self._j({"ok": True, "mock": True, "results": results})
            elif self.path == "/clear":
                self._j({"ok": True, "mock": True, "cleared": body.get("ids", [])})
            else:
                self._j({"ok": False, "mock": True, "error": "not found"}, 404)

    return ThreadingHTTPServer(("127.0.0.1", port), H)
