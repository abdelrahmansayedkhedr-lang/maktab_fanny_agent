# -*- coding: utf-8 -*-
"""جسر AutoCAD عبر COM (win32com) — يرسم خطة العناصر داخل AutoCAD المفتوح على جهاز المستخدم.
بديل حقيقي عند غياب AutoCAD: كتابة DXF بـ ezdxf (ملف قابل للتحرير في أي كاد).
الاختبار هنا: مسار DXF البديل + محاكاة COM (mock) — التحقق الحقيقي مع AutoCAD على جهاز المستخدم.
"""

import os


class AutoCADNotAvailable(Exception):
    pass


def _com_call(fn):
    from functools import wraps

    @wraps(fn)
    def run(*args, **kwargs):
        try:
            import pythoncom
        except ImportError:
            return fn(*args, **kwargs)
        pythoncom.CoInitialize()
        try:
            return fn(*args, **kwargs)
        finally:
            pythoncom.CoUninitialize()

    return run


def _coords(*args):
    import pythoncom
    from win32com.client import VARIANT

    return VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, tuple(map(float, args)))


@_com_call
def autocad_status():
    """كشف صادق: connected لو AutoCAD شغال وبيرد على COM، وإلا not_detected مع السبب."""
    try:
        import win32com.client  # noqa
    except Exception as e:
        return {
            "state": "not_detected",
            "detail": f"pywin32 غير مثبتة على هذا الجهاز ({e}) — ثبّت بحزمة pip install pywin32 ثم أعد المحاولة.",
        }
    try:
        app = win32com.client.GetActiveObject("AutoCAD.Application")
        try:
            ver = app.Version
        except Exception:
            ver = "?"
        return {"state": "connected", "detail": f"AutoCAD متصل (نسخة COM: {ver})"}
    except Exception as e:
        return {
            "state": "not_detected",
            "detail": (
                "AutoCAD غير مفتوح على هذا الجهاز. افتح AutoCAD وسيب لوحة فاضية مفتوحة ثم دوّس «ابعت لـ AutoCAD». "
                f"تفاصيل COM: {e}"
            )[:400],
        }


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
                f"AutoCAD غير مثبت أو غير مفتوح على هذا الجهاز. التفاصيل: {e}"
            )


@_com_call
def draw_plan_in_autocad(plan, save_dwg_path=None):
    """يرسم كائنات حقيقية في AutoCAD عبر COM على ويندوز: LWPOLYLINE مغلقة + بلوك MF_ELEM بـ ATTRIB + XDATA."""
    results = []
    app = _get_app()
    tested_with = "AutoCAD COM حقيقي"
    doc = app.ActiveDocument
    ms = doc.ModelSpace
    from core.exports import LAYER_BY_TYPE

    for name in set(LAYER_BY_TYPE.values()) | {"MF-OTHER", "MF-WALLS", "MF-SLABS"}:
        doc.Layers.Add(name)
    try:
        blk = doc.Blocks.Item("MF_ELEM")
    except Exception:
        blk = doc.Blocks.Add(_coords(0, 0, 0), "MF_ELEM")
        blk.AddLine(_coords(0, 0, 0), _coords(1, 0, 0))
        for index, tag in enumerate(
            (
                "ID",
                "NAME",
                "TYPE",
                "CATEGORY",
                "LEVEL",
                "MATERIAL",
                "HOST",
                "LENGTH",
                "HEIGHT",
                "DIAMETER",
                "SHAPE",
                "QTY",
            )
        ):
            blk.AddAttribute(
                0.12,
                0 if tag in ("ID", "DIAMETER") else 1,
                tag,
                _coords(0, 0.14 * index, 0),
                tag,
                "",
            )
    for el in plan["elements"]:
        try:
            import math as _m

            el = {**el.get("geometry", {}), **el}
            if "x1" in el and el["type"] in ("wall", "slab"):
                x1, y1, x2, y2 = el["x1"], el["y1"], el["x2"], el["y2"]
                L = _m.hypot(x2 - x1, y2 - y1) or 1.0
                t = float(el.get("dimensions", {}).get("thickness", 0.2))
                nx, ny = -(y2 - y1) / L * t / 2, (x2 - x1) / L * t / 2
                pts = [
                    x1 - nx,
                    y1 - ny,
                    x2 - nx,
                    y2 - ny,
                    x2 + nx,
                    y2 + ny,
                    x1 + nx,
                    y1 + ny,
                    x1 - nx,
                    y1 - ny,
                ]
                obj = ms.AddLightWeightPolyline(_coords(*pts[:-2]))
                obj.Closed = True
                try:
                    obj.Layer = {"wall": "MF-WALLS", "slab": "MF-SLABS"}.get(
                        el["type"], "MF-OTHER"
                    )
                except Exception:
                    pass
                _com_insert(
                    ms, el, (x1 + x2) / 2, (y1 + y2) / 2, L, _m.atan2(y2 - y1, x2 - x1)
                )
                results.append(
                    {
                        "id": el["id"],
                        "status": "ok",
                        "note": "closed LWPOLYLINE + MF_ELEM ATTRIB",
                    }
                )
            elif "x1" in el:
                x1, y1, x2, y2 = el["x1"], el["y1"], el["x2"], el["y2"]
                L = _m.hypot(x2 - x1, y2 - y1) or 1.0
                _com_insert(ms, el, x1, y1, L, _m.atan2(y2 - y1, x2 - x1))
                results.append(
                    {
                        "id": el["id"],
                        "status": "ok",
                        "note": "MF_ELEM block insert with ATTRIBs",
                    }
                )
            elif "x" in el:
                _com_insert(
                    ms,
                    el,
                    el["x"],
                    el["y"],
                    float(el.get("sx", 1) or 1),
                    _m.radians(float(el.get("rot", 0) or 0)),
                )
                results.append(
                    {
                        "id": el["id"],
                        "status": "ok",
                        "note": "MF_ELEM block insert with ATTRIBs",
                    }
                )
            else:
                results.append(
                    {"id": el["id"], "status": "skipped", "note": "no geometry"}
                )
        except Exception as e:
            results.append({"id": el["id"], "status": "error", "note": str(e)[:200]})
    saved = None
    if save_dwg_path:
        try:
            doc.SaveAs(os.path.abspath(save_dwg_path))
            saved = save_dwg_path
        except Exception as e:
            results.append({"id": "SAVE", "status": "error", "note": str(e)[:200]})
    return {
        "tested_with": tested_with,
        "results": results,
        "saved_dwg": saved,
        "ok_count": sum(1 for r in results if r["status"] == "ok"),
    }


def _com_insert(ms, el, x, y, sx, rot):
    """إدراج بلوك MF_ELEM وملء ATTRIBs من المانيفست (نفس الأرقام في كل صيغة)."""
    from core.exports import _attribs_for, LAYER_BY_TYPE

    ins = ms.InsertBlock(_coords(x, y, 0), "MF_ELEM", sx, 1.0, 1.0, rot)
    try:
        ins.Layer = LAYER_BY_TYPE.get(el["type"], "MF-OTHER")
    except Exception:
        pass
    attmap = dict(_attribs_for(el))
    seen = set()
    for a in ins.GetAttributes():
        a.TextString = str(attmap.get(a.TagString, ""))[:120]
        seen.add(a.TagString)
    if not set(attmap).issubset(seen):
        raise AutoCADNotAvailable("تعريف البلوك MF_ELEM ناقص. افتح لوحة فارغة.")
    return ins


def write_dxf_fallback(plan, dxf_path):
    """البديل الحقيقي عند غياب AutoCAD: DXF كائنات كامل (بلوكات+ATTRIB+LWPOLYLINE مغلقة) — مش خطوط عمياء."""
    from core.exports import write_model_dxf

    return write_model_dxf(plan, dxf_path)
