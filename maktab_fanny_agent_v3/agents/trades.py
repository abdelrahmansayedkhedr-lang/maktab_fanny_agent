# -*- coding: utf-8 -*-
"""وكلاء المكتب الفني التخصصيين — كل وكيل شغله محدد وبيسلم للّي بعده."""
from core.boq import compute_boq, priced_rows


class BaseAgent:
    name = "وكيل"
    role = ""

    def run(self, ctx):
        raise NotImplementedError


class SurveyAgent(BaseAgent):
    """وكيل الحصر: يقرأ اللوحة ويطلع الكميات."""
    name = "SURVEY"
    role = "حصر كميات من اللوحات"

    def run(self, ctx):
        items, meta = compute_boq(ctx["data"], ctx["cfg"])
        ctx["items"], ctx["meta"] = items, meta
        ctx["log"].append(f"SURVEY: حصر {meta['n_wall_lines']} خط حائط، طول حوائط {meta['wall_len']} م")
        return ctx


class ReviewAgent(BaseAgent):
    """وكيل المراجعة: فحص اكتمال اللوحة وتناسق الأبعاد."""
    name = "REVIEW"
    role = "مراجعة اللوحات"

    def run(self, ctx):
        notes, issues = [], []
        meta = ctx.get("meta", {})
        if meta.get("n_dims", 0) == 0:
            issues.append("لا توجد أبعاد (DIMENSIONS) في اللوحة — تأكد من مقياس الرسم")
        if meta.get("wall_len", 0) == 0:
            issues.append("لم يتم العثور على خطوط حوائط — راجع أسماء الطبقات (Layers)")
        if meta.get("n_texts", 0) == 0:
            notes.append("لا توجد نصوص/تسميات غرف في اللوحة")
        if ctx["data"].get("extents") is None:
            issues.append("اللوحة فارغة أو لا تحتوي عناصر هندسية")
        for lay in ctx["data"]["layers"]:
            notes.append(f"طبقة: {lay}")
        ctx["review_notes"] = notes
        ctx["review_issues"] = issues
        ctx["log"].append(f"REVIEW: {len(issues)} ملاحظة مراجعة، {len(notes)} معلومة")
        return ctx


class PricingAgent(BaseAgent):
    """وكيل المقايسة: يسعّر البنود حسب جدول الأسعار."""
    name = "PRICING"
    role = "تسعير المقايسة"

    def run(self, ctx):
        rows, total = priced_rows(ctx["items"], ctx["cfg"])
        ctx["rows"], ctx["total"] = rows, total
        ctx["log"].append(f"PRICING: إجمالي المقايسة {total} ج.م")
        return ctx


class ReportAgent(BaseAgent):
    """وكيل التقارير: يحوّل النتائج لمستندات Word و Excel."""
    name = "REPORT"
    role = "إصدار التقارير"

    def run(self, ctx):
        from core.report import write_word_full, write_excel_full
        out = ctx["outdir"]
        import os
        os.makedirs(out, exist_ok=True)
        base = ctx.get("base", "project")
        title = f"تقرير مكتب فني — {base}"
        # مانيفيست العناصر المرقمة + التسليح (نفس الأرقام في كل المخرجات)
        plan = None
        try:
            from core.element_plan import build_element_plan
            plan = build_element_plan(ctx["data"]["path"], ctx["cfg"])
            ctx["plan"] = plan
            ctx["rebar_schedule"] = plan.get("rebar_schedule", [])
        except Exception as e:
            ctx["log"].append(f"REPORT: تعذر بناء مانيفيست العناصر: {e}")
        sections = [
            ("ملخص الحصر", [
                f"طول الحوائط الكلي: {ctx['meta']['wall_len']} م",
                f"عدد الأبواب: {ctx['meta']['n_doors']} — عدد النوافذ: {ctx['meta']['n_windows']}",
                f"عدد الأعمدة المكتشفة: {ctx['meta']['n_columns']}",
                f"مساحة الدور التقريبية: {ctx['meta']['floor_area']} م2",
            ]),
            ("ملاحظات المراجعة", ctx.get("review_notes", []) + ctx.get("review_issues", [])),
            ("سجل الوكلاء", ctx.get("log", [])),
        ]
        wpath = os.path.join(out, base + "_report.docx")
        xpath = os.path.join(out, base + "_boq.xlsx")
        write_word_full(wpath, title, sections, ctx["rows"], ctx["total"], ctx["meta"], plan=plan)
        write_excel_full(xpath, title, ctx["rows"], ctx["total"], plan=plan)
        ctx["word_path"], ctx["excel_path"] = wpath, xpath
        ctx["log"].append(f"REPORT: صدر {os.path.basename(wpath)} و {os.path.basename(xpath)}")
        return ctx


def default_pipeline():
    return [SurveyAgent(), ReviewAgent(), PricingAgent(), ReportAgent()]
