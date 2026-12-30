# -*- coding: utf-8 -*-
"""عميل جسر ASD (Autodesk Structural Detailing): نفس بروتوكول Revit على 127.0.0.1:8767.
الحالات الصادقة: not_detected / installed_not_registered / connected / busy / error.
ملحوظة واقعية: ASD منتج قديم (آخر إصداراته 2016-2018 تقريبًا) وواجهة برمجته محدودة؛
لو مش مسجل على الجهاز، البديل الحقيقي هو تصدير DXF + قائمة العناصر الإنشائية للاستيراد اليدوي.
هذا العميل قابل للاختبار هنا ضد خادم وهمي (mock) — التنفيذ الحقيقي داخل ASD على جهاز المستخدم."""
import json, os, urllib.request

ASD_BRIDGE_URL = os.environ.get("ASD_BRIDGE_URL", "http://127.0.0.1:8767")
STRUCTURAL_TYPES = {"column", "wall", "floor", "stair"}


class ASDNotAvailable(Exception):
    pass


def _req(method, path, payload=None, timeout=30):
    url = ASD_BRIDGE_URL.rstrip("/") + path
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if data else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def asd_status(timeout=5):
    try:
        out = _req("GET", "/status", timeout=timeout)
        if not out.get("registered", True):
            return {"state": "installed_not_registered",
                    "detail": "ASD موجود لكن الجسر غير مسجل — شغّل إضافة ASDBridge داخل ASD (راجع README). التفاصيل: " + str(out)}
        return {"state": "busy" if out.get("busy") else "connected", "detail": out}
    except Exception as e:
        return {"state": "not_detected",
                "detail": ("لا يوجد جسر ASD على " + ASD_BRIDGE_URL +
                           " — إما ASD مش مثبت/مش مفتوح، أو إضافة ASDBridge غير محمّلة. "
                           "البديل المتاح فورًا: تصدير DXF الإنشائي من زر التصدير. (" + str(e)[:160] + ")")}


def send_plan_to_asd(plan, timeout=600):
    """يرسل العناصر الإنشائية فقط (أعمدة/حوائط/بلاطات/سلالم) لجسر ASD."""
    st = asd_status()
    if st["state"] == "not_detected":
        raise ASDNotAvailable(st["detail"])
    if st["state"] == "installed_not_registered":
        raise ASDNotAvailable(st["detail"])
    if st["state"] == "busy":
        raise ASDNotAvailable("جسر ASD مشغول حاليًا — انتظر ثم أعد المحاولة.")
    structural = {"source": plan.get("source"), "wall_height": plan.get("wall_height"),
                  "elements": [e for e in plan.get("elements", []) if e.get("type") in STRUCTURAL_TYPES],
                  "counts": {}}
    return _req("POST", "/build", {"plan": structural}, timeout=timeout)


def mock_asd_server(port=8767):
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
                self._j({"ok": True, "mock": True, "registered": True, "busy": False,
                         "version": "ASD MOCK"})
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
                results = [{"id": e.get("id"), "status": "ok",
                            "note": f"MOCK ASD created {e.get('type')} from layer {e.get('layer')}"}
                           for e in plan.get("elements", [])]
                self._j({"ok": True, "mock": True, "results": results})
            else:
                self._j({"ok": False, "mock": True, "error": "not found"})

    return ThreadingHTTPServer(("127.0.0.1", port), H)
