# -*- coding: utf-8 -*-
"""عميل جسر Revit: يكلم إضافة Revit المحلية (C# add-in) عبر HTTP على 127.0.0.1:8766.
الحالات الصادقة: not_detected (مفيش Revit/add-in) / addin_not_loaded /
connected / busy / error. البروتوكول:
  GET  /status            -> {ok, revit_version, document, busy}
  POST /build {plan}      -> {results:[{id,status,note}]}  (إنشاء داخل معاملات Revit)
  POST /clear             -> حذف عناصر الخطة السابقة (حسب ids)
هذا العميل نفسه قابل للاختبار هنا ضد خادم وهمي (mock) يطبق نفس البروتوكول —
التحقق الحقيقي داخل Revit بيحصل على جهاز المستخدم بعد بناء الإضافة.
"""
import json, os, urllib.request, urllib.error

REVIT_BRIDGE_URL = os.environ.get("REVIT_BRIDGE_URL", "http://127.0.0.1:8766")


class RevitNotDetected(Exception):
    pass


def _req(method, path, payload=None, timeout=30):
    url = REVIT_BRIDGE_URL.rstrip("/") + path
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if data else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def revit_status(timeout=5):
    """حالة صادقة: يرجع dict فيه state + تفاصيل."""
    try:
        out = _req("GET", "/status", timeout=timeout)
        state = "busy" if out.get("busy") else "connected"
        return {"state": state, "detail": out}
    except Exception as e:
        return {"state": "not_detected",
                "detail": ("لا يوجد جسر Revit على " + REVIT_BRIDGE_URL +
                           " — إما Revit مش مفتوح، أو إضافة MaktabFannyBridge مش محمّلة. "
                           "راجع README_REVIT_AR.md داخل الحزمة. (" + str(e)[:160] + ")")}


def build_in_revit(plan, timeout=600):
    """يرسل خطة العناصر للإضافة. يرجع تقرير النتائج لكل عنصر."""
    st = revit_status()
    if st["state"] == "not_detected":
        raise RevitNotDetected(st["detail"])
    if st["state"] == "busy":
        raise RevitNotDetected("جسر Revit مشغول حاليًا ببناء آخر — انتظر اكتماله ثم أعد المحاولة.")
    out = _req("POST", "/build", {"plan": plan}, timeout=timeout)
    return out


def mock_revit_server(port=8766):
    """خادم وهمي للاختبار المحلي فقط — يطبق نفس البروتوكول ويُعلَّم MOCK في كل رد."""
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _j(self, obj):
            body = json.dumps(obj).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/status":
                self._j({"ok": True, "mock": True, "revit_version": "MOCK",
                         "document": "MockProject.rvt", "busy": False})
            else:
                self._j({"ok": False, "mock": True, "error": "not found"})

        def do_POST(self):
            n = int(self.headers.get("Content-Length", 0) or 0)
            raw = self.rfile.read(n) if n else b"{}"
            try:
                body = json.loads(raw.decode("utf-8"))
            except Exception:
                body = {}
            if self.path == "/build":
                plan = body.get("plan", {})
                results = []
                for el in plan.get("elements", []):
                    # محاكاة رفض عنصر واحد (للتحقق من مسار الخطأ/إعادة المحاولة الظاهر)
                    if el.get("id") == "E00003":
                        results.append({"id": el["id"], "status": "error",
                                        "note": "MOCK: عنصر مرفوض تجريبيًا — السبب: طول صفر/معامل غير صالح"})
                    else:
                        results.append({"id": el["id"], "status": "ok",
                                        "note": f"MOCK created {el.get('type')} from layer {el.get('layer')}"})
                self._j({"ok": True, "mock": True, "results": results})
            elif self.path == "/clear":
                self._j({"ok": True, "mock": True, "cleared": body.get("ids", [])})
            else:
                self._j({"ok": False, "mock": True, "error": "not found"})

    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    return srv
