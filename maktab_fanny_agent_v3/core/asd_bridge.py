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

