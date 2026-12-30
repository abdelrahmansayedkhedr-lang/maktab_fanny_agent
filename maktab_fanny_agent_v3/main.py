# -*- coding: utf-8 -*-
"""
وكيل المكتب الفني المحلي (v2) — حصر كميات ومقايسة وتقارير من لوحات DXF.

التشغيل:
  python main.py plan.dxf                 حصر + مقايسة + تقرير Word/Excel
  python main.py --demo                   تجربة بلوحة جاهزة
  python main.py --selftest               فحص شامل لكل الأدوات (من غير واجهة)
  python main.py plan.dxf --ask "..."     سؤال للموديل المحلي Ollama (اختياري)
"""
import argparse, os, sys, traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# --- فحص مبكر: لو المكتبات ناقصة نقول للمستخدم الحل فورًا بدل كراش خام ---
_missing = []
for _mod, _pip in [("ezdxf", "ezdxf"), ("openpyxl", "openpyxl"), ("docx", "python-docx")]:
    try:
        __import__(_mod)
    except Exception:
        _missing.append(_pip)
if _missing:
    print("مكتبة ناقصة على الجهاز: " + ", ".join(_missing))
    print("الحل: شغّل ملف run.bat (هو هيثبت المكتبات تلقائيًا)، "
          "أو نفّذ يدويًا:  pip install -r requirements.txt")
    sys.exit(2)

from core.dxf_reader import read_dxf
from core.boq import load_config
from core import brain
from agents.trades import default_pipeline


def run_pipeline(dxf_path, outdir, cfg):
    # دعم DWG: تحويل تلقائي لأداة مجانية لو الملف DWG
    if dxf_path.lower().endswith(".dwg"):
        from core.dwg_convert import convert_dwg_to_dxf, DwgConvertError
        try:
            dxf_path = convert_dwg_to_dxf(dxf_path)
        except DwgConvertError as e:
            raise RuntimeError(str(e))
    data = read_dxf(dxf_path)
    ctx = {
        "data": data, "cfg": cfg, "outdir": outdir,
        "base": os.path.splitext(os.path.basename(dxf_path))[0],
        "log": [f"START: قراءة {os.path.basename(dxf_path)} — {len(data['lines'])} خط، {len(data['layers'])} طبقة"],
    }
    for agent in default_pipeline():
        agent.run(ctx)
    # حصر إضافي للسلالم لو اللوحة فيها عناصر سلم (من غير ما يلغي الحصر العام)
    from core.stair_boq import compute_stair_boq
    s_items, s_meta = compute_stair_boq(data)
    if s_meta.get("stair_lines_total", 0) > 0:
        ctx["stair_items"] = s_items
        ctx["stair_meta"] = s_meta
        ctx["log"].append(f"STAIR: {s_meta['stair_lines_total']} خط سلم، {s_meta['rail_lines_total']} خط درابزين")
    return ctx


def print_summary(ctx):
    print("\n" + "=" * 60)
    print("ملخص الحصر:")
    for name, qty, unit, rate, val in ctx["rows"]:
        print(f"  {name:<28} {qty:>10} {unit:<5} × {rate} = {val} ج.م")
    print(f"  الإجمالي العام: {ctx['total']} ج.م")
    if ctx.get("review_issues"):
        print("\nملاحظات مراجعة:")
        for i in ctx["review_issues"]:
            print(f"  - {i}")
    print("\nسجل الوكلاء:")
    for ln in ctx["log"]:
        print(f"  {ln}")
    print(f"\nالملفات الصادرة:\n  {ctx['word_path']}\n  {ctx['excel_path']}")
    if ctx.get("stair_items"):
        print("\nحصر السلالم (من اللوحة مباشرة):")
        for name, qty, unit in ctx["stair_items"]:
            print(f"  {name:<45} {qty:>8} {unit}")


def friendly_error(exc):
    """ترجمة الأخطاء الشائعة لرسائل عربية تقول للمستخدم يعمل إيه بالظبط."""
    from core.selftest import write_log, check_imports
    write_log(traceback.format_exc())
    msg = str(exc)
    if isinstance(exc, ModuleNotFoundError) or "No module named" in msg:
        ok, missing = check_imports()
        return ("مكتبة ناقصة على الجهاز: " + (", ".join(missing) or msg) + "\n"
                "الحل: شغّل ملف run.bat تاني (هو هيثبت المكتبات تلقائيًا)، "
                "أو نفّذ يدويًا:  pip install -r requirements.txt\n"
                "التفاصيل الكاملة في ملف error_log.txt")
    if "No such file" in msg or isinstance(exc, FileNotFoundError):
        return ("الملف مش موجود.\n"
                "تأكد إن مسار اللوحة صح، وإنك اخترت ملف .dxf فعلًا (مش .dwg).\n"
                "لو عندك DWG: افتحه في AutoCAD واعمله Save As بنسق DXF، أو استخدم أمر DXFOUT.")
    if "ezdxf" in msg.lower() or "DXF" in msg:
        return ("ملف اللوحة تالف أو نسقته مش مدعومة.\n"
                "جرّب تفتح الملف في AutoCAD وتعمل له Save As بصيغة DXF (نسخة 2010 أو أحدث)، "
                "ثم شغّله تاني.")
    return ("حصل خطأ غير متوقع.\n"
            "التفاصيل في ملف error_log.txt — ابعتهولي وهصلحه.\n"
            "الخطأ: " + msg)


def main():
    ap = argparse.ArgumentParser(description="وكيل المكتب الفني المحلي (v2)")
    ap.add_argument("dxf", nargs="?", help="مسار ملف اللوحة DXF")
    ap.add_argument("--demo", action="store_true", help="تشغيل على اللوحة التجريبية")
    ap.add_argument("--selftest", action="store_true", help="فحص شامل لكل الأدوات")
    ap.add_argument("--ask", default=None, help="سؤال للموديل المحلي Ollama بعد الحصر")
    ap.add_argument("--out", default="output", help="مجلد المخرجات")
    args = ap.parse_args()

    here = os.path.dirname(os.path.abspath(__file__))
    cfg = load_config(os.path.join(here, "config.json"))

    if args.selftest:
        from core.selftest import run_selftest
        print("جاري الفحص الذاتي لكل الأدوات...\n")
        res = run_selftest(cfg)
        for s in res["steps"]:
            print("  ✓ " + s)
        if res["ok"]:
            print("\nالنتيجة: كل الأدوات شغالة ✓")
            print("الملفات الناتجة في مجلد output:")
            print("  " + res["ctx"]["word_path"])
            print("  " + res["ctx"]["excel_path"])
            return 0
        print("\nالنتيجة: فيه مشكلة ✗")
        print(friendly_error(Exception(res["error"] or "selftest_failed")))
        return 1

    dxf_path = args.dxf
    if args.demo:
        from make_demo import make_demo
        dxf_path = make_demo(os.path.join(here, "demo_plan.dxf"))
        print(f"تم توليد اللوحة التجريبية: {dxf_path}")

    if not dxf_path or not os.path.exists(dxf_path):
        print("لم يتم تحديد ملف DXF صالح.")
        ap.print_help()
        return 1

    outdir = args.out if os.path.isabs(args.out) else os.path.join(os.getcwd(), args.out)
    try:
        ctx = run_pipeline(dxf_path, outdir, cfg)
    except Exception as e:
        print(friendly_error(e))
        return 1
    print_summary(ctx)

    if args.ask:
        if brain.ollama_available(cfg):
            prompt = (f"أنت مهندس مكتب فني. نتائج حصر اللوحة: {ctx['meta']}\n"
                      f"المقايسة: {ctx['rows']}\nالإجمالي: {ctx['total']} ج.م\n\nسؤال المهندس: {args.ask}")
            print("\nإجابة الموديل المحلي:\n" + brain.ask_local(cfg, prompt))
        else:
            print("\nالموديل المحلي (Ollama) مش مفعّل أو مش شغال. "
                  "فعّله من config.json (ollama.enabled=true) بعد تثبيت Ollama على جهازك.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
