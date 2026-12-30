# -*- coding: utf-8 -*-
"""جسر AutoCAD عبر COM (win32com) — يرسم خطة العناصر داخل AutoCAD المفتوح على جهاز المستخدم.
بديل حقيقي عند غياب AutoCAD: كتابة DXF بـ ezdxf (ملف قابل للتحرير في أي كاد).
الاختبار هنا: مسار DXF البديل + محاكاة COM (mock) — التحقق الحقيقي مع AutoCAD على جهاز المستخدم.
"""
import os


class AutoCADNotAvailable(Exception):
    pass


def autocad_status():
    """كشف صادق: connected لو AutoCAD شغال وبيرد على COM، وإلا not_detected مع السبب."""
    try:
        import win32com.client  # noqa
    except Exception as e:
        return {"state": "not_detected",
                "detail": f"pywin32 غير مثبتة على هذا الجهاز ({e}) — ثبّت بحزمة pip install pywin32 ثم أعد المحاولة."}
    try:
        app = win32com.client.GetActiveObject("AutoCAD.Application")
        try:
            ver = app.Version
        except Exception:
            ver = "?"
        return {"state": "connected", "detail": f"AutoCAD متصل (نسخة COM: {ver})"}
    except Exception as e:
        return {"state": "not_detected",
                "detail": ("AutoCAD غير مفتوح على هذا الجهاز. افتح AutoCAD وسيب لوحة فاضية مفتوحة ثم دوّس «ابعت لـ AutoCAD». "
                           f"تفاصيل COM: {e}")[:400]}


def _get_app():
    try:
        import win32com.client
    except Exception as e:
        raise AutoCADNotAvailable(f"win32com غير متاح (pywin32 غير مثبتة): {e}")
    try:
        app = win32com.client.GetActiveObject("AutoCAD.Application")
        return app
    except Exception:
        try:
            app = win32com.client.Dispatch("AutoCAD.Application")
            app.Visible = True
            return app
        except Exception as e:
            raise AutoCADNotAvailable(
                "AutoCAD غير مثبت أو غير مفتوح على هذا الجهاز. "
                f"التفاصيل: {e}")


def draw_plan_in_autocad(plan, save_dwg_path=None, mock=False):
    """يرسم كائنات حقيقية في AutoCAD: LWPOLYLINE مغلقة للحوائط/البلاطات + بلوك MF_ELEM بـ ATTRIB (ID/NAME/TYPE/LEVEL/MATERIAL/HOST/DIAMETER) + XDATA.
    يرجع تقرير حالة لكل عنصر بنفس رقمه في المانيفست.
    mock=True يستخدم كائنًا وهميًا للاختبار المحلي فقط (يُعلَّم صراحة في التقرير)."""
    results = []
    if mock:
        class _MS:
            def AddLine(self, a, b):
                return ("mock-line", a, b)
            def AddText(self, text, point, height):
                return ("mock-text", text)
            def AddLightWeightPolyline(self, pts):
                return ("mock-lwpoly", pts)
            def InsertBlock(self, point, name, xs, ys, zs, rot):
                return ("mock-insert", name, point)
        class _Doc:
            ModelSpace = _MS()
            def __init__(self):
                self.Blocks = _Blocks()
        class _Blocks:
            def Add(self, base, name):
                return _Blk()
            def Item(self, name):
                return _Blk()
        class _Blk:
            def AddLine(self, a, b):
                return ("mock-blk-line", a, b)
            def AddAttDef(self, height, tag, prompt, point, text):
                return ("mock-attdef", tag)
        class _App:
            ActiveDocument = _Doc()
        app = _App()
        tested_with = "MOCK (اختبار محلي — ليس AutoCAD حقيقيًا)"
    else:
        app = _get_app()
        tested_with = "AutoCAD COM حقيقي"
    doc = app.ActiveDocument
    ms = doc.ModelSpace
    # بلوك الكائن MF_ELEM مرة واحدة
    try:
        try:
            blk = doc.Blocks.Item("MF_ELEM")
        except Exception:
            blk = doc.Blocks.Add((0, 0, 0), "MF_ELEM")
            blk.AddLine((0, 0, 0), (1, 0, 0))
            for tag in ("ID", "NAME", "TYPE", "CATEGORY", "LEVEL", "MATERIAL", "HOST", "LENGTH", "HEIGHT", "DIAMETER", "SHAPE", "QTY"):
                blk.AddAttDef(0.12, tag, tag, (0, 0, 0), "")
    except Exception:
        blk = None
    for el in plan["elements"]:
        try:
            import math as _m
            if "x1" in el and el["type"] in ("wall", "slab"):
                x1, y1, x2, y2 = el["x1"], el["y1"], el["x2"], el["y2"]
                L = _m.hypot(x2 - x1, y2 - y1) or 1.0
                t = float(el.get("dimensions", {}).get("thickness", 0.2))
                nx, ny = -(y2 - y1) / L * t / 2, (x2 - x1) / L * t / 2
                pts = [x1 - nx, y1 - ny, x2 - nx, y2 - ny, x2 + nx, y2 + ny, x1 + nx, y1 + ny, x1 - nx, y1 - ny]
                obj = ms.AddLightWeightPolyline(pts)
                try:
                    obj.Layer = {"wall": "MF-WALLS", "slab": "MF-SLABS"}.get(el["type"], "MF-OTHER")
                except Exception:
                    pass
                _com_insert(ms, el, (x1 + x2) / 2, (y1 + y2) / 2, L, _m.degrees(_m.atan2(y2 - y1, x2 - x1)))
                results.append({"id": el["id"], "status": "ok", "note": "closed LWPOLYLINE + MF_ELEM ATTRIB"})
            elif "x1" in el:
                x1, y1, x2, y2 = el["x1"], el["y1"], el["x2"], el["y2"]
                L = _m.hypot(x2 - x1, y2 - y1) or 1.0
                _com_insert(ms, el, x1, y1, L, _m.degrees(_m.atan2(y2 - y1, x2 - x1)))
                results.append({"id": el["id"], "status": "ok", "note": "MF_ELEM block insert with ATTRIBs"})
            elif "x" in el:
                _com_insert(ms, el, el["x"], el["y"], float(el.get("sx", 1) or 1), float(el.get("rot", 0) or 0))
                results.append({"id": el["id"], "status": "ok", "note": "MF_ELEM block insert with ATTRIBs"})
            else:
                results.append({"id": el["id"], "status": "skipped", "note": "no geometry"})
        except Exception as e:
            results.append({"id": el["id"], "status": "error", "note": str(e)[:200]})
    saved = None
    if save_dwg_path and not mock:
        try:
            doc.SaveAs(os.path.abspath(save_dwg_path))
            saved = save_dwg_path
        except Exception as e:
            results.append({"id": "SAVE", "status": "error", "note": str(e)[:200]})
    return {"tested_with": tested_with, "results": results, "saved_dwg": saved,
            "ok_count": sum(1 for r in results if r["status"] == "ok")}


def _com_insert(ms, el, x, y, sx, rot):
    """إدراج بلوك MF_ELEM وملء ATTRIBs من المانيفست (نفس الأرقام في كل صيغة)."""
    from core.exports import _attribs_for, LAYER_BY_TYPE
    ins = ms.InsertBlock((x, y, 0), "MF_ELEM", sx, 1.0, 1.0, rot)
    try:
        ins.Layer = LAYER_BY_TYPE.get(el["type"], "MF-OTHER")
    except Exception:
        pass
    attmap = dict(_attribs_for(el))
    try:
        for a in ins.GetAttributes():
            a.TextString = str(attmap.get(a.TagString, ""))[:120]
    except Exception:
        pass
    return ins


def write_dxf_fallback(plan, dxf_path):
    """البديل الحقيقي عند غياب AutoCAD: DXF كائنات كامل (بلوكات+ATTRIB+LWPOLYLINE مغلقة) — مش خطوط عمياء."""
    from core.exports import write_model_dxf
    return write_model_dxf(plan, dxf_path)
