# -*- coding: utf-8 -*-
"""فحص ذاتي: يتأكد إن كل الأدوات شغالة (قراءة DXF + حصر + تسعير + Word + Excel)
ويكتب سجل أخطاء واضح بالعربي لو حاجة وقعت."""
import os, sys, traceback

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def log_path():
    return os.path.join(HERE, "error_log.txt")


def write_log(text):
    try:
        with open(log_path(), "a", encoding="utf-8") as f:
            f.write(text + "\n")
    except Exception:
        pass


def check_imports():
    """يرجع (ok, missing_list) — missing فيها أسماء الحزم الناقصة."""
    missing = []
    for mod, pipname in [("ezdxf", "ezdxf"), ("openpyxl", "openpyxl"), ("docx", "python-docx")]:
        try:
            __import__(mod)
        except Exception:
            missing.append(pipname)
    return (len(missing) == 0), missing


def run_selftest(cfg=None):
    """يشغّل خط كامل على اللوحة التجريبية ويرجع dict بالنتيجة."""
    result = {"ok": False, "steps": [], "error": None}
    try:
        ok, missing = check_imports()
        if not ok:
            result["steps"].append(f"مكتبات ناقصة: {', '.join(missing)}")
            result["error"] = ("missing_deps:" + ",".join(missing))
            return result
        result["steps"].append("المكتبات الأساسية موجودة (ezdxf / openpyxl / python-docx)")

        sys.path.insert(0, HERE)
        from make_demo import make_demo
        from main import run_pipeline
        from core.boq import load_config

        demo = make_demo(os.path.join(HERE, "demo_plan.dxf"))
        result["steps"].append("تم توليد اللوحة التجريبية")

        if cfg is None:
            cfg = load_config(os.path.join(HERE, "config.json"))
        outdir = os.path.join(HERE, "output")
        ctx = run_pipeline(demo, outdir, cfg)
        result["steps"].append(f"الحصر اشتغل: {ctx['meta']}")
        result["steps"].append(f"التسعير اشتغل: الإجمالي {ctx['total']} ج.م")

        for p in (ctx["word_path"], ctx["excel_path"]):
            if not (os.path.exists(p) and os.path.getsize(p) > 1000):
                result["error"] = "output_missing:" + p
                return result
        result["steps"].append("ملفات Word و Excel اتولدت بنجاح")

        # تحقق فعلي إن الملفات سليمة وقابلة للفتح
        from docx import Document
        d = Document(ctx["word_path"])
        if not d.paragraphs:
            result["error"] = "docx_empty"
            return result
        from openpyxl import load_workbook
        wb = load_workbook(ctx["excel_path"])
        ws = wb.active
        if ws.max_row < 3:
            result["error"] = "xlsx_empty"
            return result
        result["steps"].append("تم فتح ملفي Word و Excel والتحقق من سلامتهما")

        result["ctx"] = {k: ctx[k] for k in ("meta", "total", "rows", "word_path", "excel_path") if k in ctx}
        result["ok"] = True
        return result
    except Exception:
        tb = traceback.format_exc()
        write_log("=== SELFTEST FAILED ===\n" + tb)
        result["error"] = tb
        result["steps"].append("وقع خطأ — التفاصيل في error_log.txt")
        return result
