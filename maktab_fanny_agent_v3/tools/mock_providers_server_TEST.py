# -*- coding: utf-8 -*-
"""[TEST-MOCK] TEST ONLY — خادم اختبار محلي لبروتوكول Gemini وOpenAI-compatible وتصنيف أخطاء 401.
ملاحظة صريحة: هذا اختبار بروتوكول محلي فقط وليس مكالمة حية مع خوادم المزودين.
المكالمات الحية تتم بمفاتيح المستخدم الحقيقية على جهازه من تبويب «الربط والنماذج»."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer


def create_mock_provider_server(port=0, valid_key="TEST_VALID_KEY"):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *_a):
            pass

        def _json(self, code, obj):
            b = json.dumps(obj).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_POST(self):
            ln = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(ln).decode("utf-8") or "{}")
            # Gemini protocol
            if ":generateContent" in self.path:
                if f"key={valid_key}" not in self.path:
                    return self._json(401, {"error": {"message": "TEST: Invalid API key"}})
                return self._json(200, {
                    "candidates": [{"content": {"parts": [{"text": "TEST-OK-GEMINI"}]}}]
                })
            # OpenAI-compatible protocol
            if self.path.endswith("/chat/completions"):
                auth = self.headers.get("Authorization") or ""
                if auth != f"Bearer {valid_key}":
                    return self._json(401, {"error": {"message": "TEST: Unauthorized"}})
                return self._json(200, {
                    "choices": [{"message": {"content": "TEST-OK-OPENAI"}}],
                    "echo_model": body.get("model", ""),
                })
            return self._json(404, {"error": {"message": "TEST: Endpoint not found"}})

    return HTTPServer(("127.0.0.1", port), H)
