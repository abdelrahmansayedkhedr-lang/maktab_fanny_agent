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
    headers = {"Content-Type": "application/json","X-ERTH-Approval":"write"} if data else {}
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
    if not out.get("ok",True):
        raise RevitNotDetected(out.get("error") or "تعذر اعتماد معاملة Revit")
    return out

