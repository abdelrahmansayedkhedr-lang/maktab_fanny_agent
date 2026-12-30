# -*- coding: utf-8 -*-
"""كتابة مخرجات المكتب الفني: تقرير Word ومقايسة Excel."""
import os
from docx import Document
from docx.shared import Pt
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill


def _rtl(par):
    pPr = par._p.get_or_add_pPr()
    bidi = pPr.makeelement("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}bidi", {})
    pPr.append(bidi)


def write_word(path, title, sections, rows, total, meta):
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Calibri"
    st.font.size = Pt(12)
    h = doc.add_heading(title, level=1)
    _rtl(h)
    for head, lines in sections:
        hh = doc.add_heading(head, level=2)
        _rtl(hh)
        for ln in lines:
            p = doc.add_paragraph(ln)
            _rtl(p)
    hh = doc.add_heading("جدول المقايسة", level=2)
    _rtl(hh)
    tbl = doc.add_table(rows=1, cols=5)
    tbl.style = "Table Grid"
    hdr = ["البند", "الكمية", "الوحدة", "السعر (ج.م)", "الإجمالي (ج.م)"]
    for i, t in enumerate(hdr):
        c = tbl.rows[0].cells[i]
        c.text = t
        _rtl(c.paragraphs[0])
    for name, qty, unit, rate, val in rows:
        cells = tbl.add_row().cells
        for i, v in enumerate([name, qty, unit, rate, val]):
            cells[i].text = str(v)
            _rtl(cells[i].paragraphs[0])
    cells = tbl.add_row().cells
    cells[0].text = "الإجمالي العام"
    _rtl(cells[0].paragraphs[0])
    cells[4].text = str(total)
    _rtl(cells[4].paragraphs[0])
    p = doc.add_paragraph("ملاحظات الحصر: " + "، ".join(f"{k} = {v}" for k, v in meta.items()))
    _rtl(p)
    doc.save(path)


def write_word_full(path, title, sections, rows, total, meta, plan=None):
    """تقرير كامل: ملخص + مقايسة + قائمة العناصر المرقمة + جدول التسليح (لكل سيخ رقمه)."""
    write_word(path, title, sections, rows, total, meta)
    if not plan:
        return path
    doc = Document(path)
    st = doc.styles["Normal"]
    st.font.name = "Calibri"
    st.font.size = Pt(11)
    hh = doc.add_heading("قائمة العناصر المرقمة (مانيفست الموديل)", level=2)
    _rtl(hh)
    els = plan.get("elements", [])
    tbl = doc.add_table(rows=1, cols=6)
    tbl.style = "Table Grid"
    for i, t in enumerate(["الرقم", "الاسم", "النوع", "الدور", "المادة", "المضيف"]):
        c = tbl.rows[0].cells[i]
        c.text = t
        _rtl(c.paragraphs[0])
    for el in els:
        cells = tbl.add_row().cells
        vals = [el.get("id", ""), el.get("name", ""), el.get("category_ar", el.get("type", "")),
                el.get("level", ""), el.get("material", ""), el.get("host_id", "") or "-"]
        for i, v in enumerate(vals):
            cells[i].text = str(v)
            _rtl(cells[i].paragraphs[0])
    sched = plan.get("rebar_schedule") or []
    hh2 = doc.add_heading("جدول التسليح — لكل سيخ رقمه", level=2)
    _rtl(hh2)
    if not sched:
        p = doc.add_paragraph("لا يوجد تسليح مولّد في هذه اللوحة (راجع قواعد التسليح في config.json).")
        _rtl(p)
    else:
        tbl2 = doc.add_table(rows=1, cols=8)
        tbl2.style = "Table Grid"
        for i, t in enumerate(["رقم السيخ", "القطر (مم)", "طول السيخ (م)", "شكل الثنية", "العدد", "الطول الكلي (م)", "الوزن (كجم)", "المضيف"]):
            c = tbl2.rows[0].cells[i]
            c.text = t
            _rtl(c.paragraphs[0])
        for s in sched:
            cells = tbl2.add_row().cells
            vals = [s["id"], s["diameter"], s["length_each"], s["shape"], s["quantity"],
                    s["total_length"], s["total_weight"], f"{s['host_id']} ({s['host_name']})"]
            for i, v in enumerate(vals):
                cells[i].text = str(v)
                _rtl(cells[i].paragraphs[0])
    doc.save(path)
    return path


def write_excel(path, title, rows, total):
    wb = Workbook()
    ws = wb.active
    ws.title = "المقايسة"
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws["A1"] = title
    ws["A1"].font = Font(bold=True, size=14)
    headers = ["البند", "الكمية", "الوحدة", "السعر (ج.م)", "الإجمالي (ج.م)"]
    fill = PatternFill("solid", fgColor="D9E2F3")
    for c, htxt in enumerate(headers, start=1):
        cell = ws.cell(row=2, column=c, value=htxt)
        cell.font = Font(bold=True)
        cell.fill = fill
        cell.alignment = Alignment(horizontal="center")
    r = 3
    for name, qty, unit, rate, val in rows:
        ws.cell(row=r, column=1, value=name)
        ws.cell(row=r, column=2, value=qty)
        ws.cell(row=r, column=3, value=unit)
        ws.cell(row=r, column=4, value=rate)
        ws.cell(row=r, column=5, value=val)
        r += 1
    ws.cell(row=r, column=1, value="الإجمالي العام").font = Font(bold=True)
    ws.cell(row=r, column=5, value=total).font = Font(bold=True)
    widths = [34, 12, 10, 14, 16]
    for i, w in enumerate(widths, start=1):
        from openpyxl.utils import get_column_letter
        ws.column_dimensions[get_column_letter(i)].width = w
    wb.save(path)
    return path


def write_excel_full(path, title, rows, total, plan=None):
    """Excel كامل: ورقة المقايسة + ورقة العناصر المرقمة + ورقة جدول التسليح."""
    write_excel(path, title, rows, total)
    if not plan:
        return path
    from openpyxl import load_workbook
    wb = load_workbook(path)
    fill = PatternFill("solid", fgColor="D9E2F3")
    ws2 = wb.create_sheet("العناصر المرقمة")
    for c, htxt in enumerate(["الرقم", "الاسم", "النوع", "العائلة", "الدور", "المادة", "المضيف", "الأبعاد", "الطبقة المصدر"], start=1):
        cell = ws2.cell(row=1, column=c, value=htxt)
        cell.font = Font(bold=True)
        cell.fill = fill
    r = 2
    for el in plan.get("elements", []):
        dims = ", ".join(f"{k}={v}" for k, v in (el.get("dimensions") or {}).items())
        vals = [el.get("id", ""), el.get("name", ""), el.get("category_ar", el.get("type", "")),
                el.get("family", ""), el.get("level", ""), el.get("material", ""),
                el.get("host_id", "") or "-", dims, el.get("layer", "")]
        for c, v in enumerate(vals, start=1):
            ws2.cell(row=r, column=c, value=v)
        r += 1
    sched = plan.get("rebar_schedule") or []
    ws3 = wb.create_sheet("جدول التسليح")
    hdr = ["رقم السيخ", "الاسم", "القطر (مم)", "طول السيخ (م)", "شكل الثنية", "العدد", "الطول الكلي (م)", "الوزن الكلي (كجم)", "العنصر المضيف (رقم)", "اسم المضيف", "نوع المضيف", "الدور"]
    fill3 = PatternFill("solid", fgColor="FCE4D6")
    for c, htxt in enumerate(hdr, start=1):
        cell = ws3.cell(row=1, column=c, value=htxt)
        cell.font = Font(bold=True)
        cell.fill = fill3
    r = 2
    for s in sched:
        vals = [s["id"], s["name"], s["diameter"], s["length_each"], s["shape"], s["quantity"],
                s["total_length"], s["total_weight"], s["host_id"], s["host_name"], s["host_type"], plan.get("default_level", "Level 1")]
        for c, v in enumerate(vals, start=1):
            ws3.cell(row=r, column=c, value=v)
        r += 1
    if sched:
        ws3.cell(row=r, column=1, value="الإجمالي").font = Font(bold=True)
        ws3.cell(row=r, column=7, value=round(sum(s["total_length"] for s in sched), 3)).font = Font(bold=True)
        ws3.cell(row=r, column=8, value=round(sum(s["total_weight"] for s in sched), 3)).font = Font(bold=True)
    from openpyxl.utils import get_column_letter
    for wsx, widths in ((ws2, [12, 18, 14, 20, 12, 22, 12, 40, 18]), (ws3, [12, 14, 11, 13, 22, 8, 14, 15, 16, 18, 12, 12])):
        for i, w in enumerate(widths, start=1):
            wsx.column_dimensions[get_column_letter(i)].width = w
    wb.save(path)
    return path
