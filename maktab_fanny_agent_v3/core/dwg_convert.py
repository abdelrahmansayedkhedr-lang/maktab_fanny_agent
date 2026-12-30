# -*- coding: utf-8 -*-
"""تحويل DWG إلى DXF بأدوات مجانية خارجية (من غير أي برنامج مدفوع):
  1) LibreDWG  -> dwg2dxf   (مجاني مفتوح المصدر)
  2) ODA File Converter -> ODAFileConverter.exe  (مجاني من Open Design Alliance)
لو ولا واحدة موجودة على جهاز المستخدم، بنرجع رسالة عربية واضحة بالبدائل.
"""
import os, shutil, subprocess, tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DWG_VERSIONS = {
    b"AC1009": "R11/R12", b"AC1012": "R13", b"AC1014": "R14",
    b"AC1015": "2000", b"AC1018": "2004", b"AC1021": "2007",
    b"AC1024": "2010", b"AC1027": "2013", b"AC1032": "2018",
}


def dwg_version(path):
    with open(path, "rb") as f:
        head = f.read(6)
    return DWG_VERSIONS.get(head, "غير معروفة (" + head.decode("ascii", "ignore") + ")")


def _find_oda():
    cands = [
        os.path.join(HERE, "ODAFileConverter.exe"),
        os.path.join(HERE, "tools", "ODAFileConverter.exe"),
        shutil.which("ODAFileConverter"),
        shutil.which("ODAFileConverter.exe"),
        r"C:\Program Files\ODA\ODAFileConverter\ODAFileConverter.exe",
        r"C:\Program Files (x86)\ODA\ODAFileConverter\ODAFileConverter.exe",
    ]
    for c in cands:
        if c and os.path.exists(c):
            return c
    return None


def _find_libredwg():
    for name in ("dwg2dxf", "dwg2dxf.exe"):
        p = shutil.which(name)
        if p:
            return p
    for cand in (os.path.join(HERE, "dwg2dxf.exe"), os.path.join(HERE, "tools", "dwg2dxf.exe")):
        if os.path.exists(cand):
            return cand
    return None


class DwgConvertError(Exception):
    pass


def convert_dwg_to_dxf(dwg_path, out_dir=None):
    """يحوّل DWG إلى DXF ويرجع مسار ملف DXF. يرمي DwgConvertError برسالة عربية عند الفشل."""
    if out_dir is None:
        out_dir = tempfile.mkdtemp(prefix="dwg2dxf_")
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.splitext(os.path.basename(dwg_path))[0]
    dxf_path = os.path.join(out_dir, base + ".dxf")

    # 1) LibreDWG
    tool = _find_libredwg()
    if tool:
        r = subprocess.run([tool, "-o", dxf_path, dwg_path],
                           capture_output=True, text=True, timeout=600)
        if os.path.exists(dxf_path) and os.path.getsize(dxf_path) > 0:
            return dxf_path
        raise DwgConvertError(
            "LibreDWG حاول يحول الملف لكن فشل (غالبًا نسخة DWG أحدث من قدرة الأداة).\n"
            "جرّب تحويل الملف مرة تانية من AutoCAD بصيغة DWG إصدار 2010 أو أقدم، "
            "أو استخدم ODA File Converter المجاني (انظر التعليمات بالأسفل).\n"
            f"تفاصيل الأداة: {(r.stderr or r.stdout or '')[:500]}")

    # 2) ODA File Converter (مجاني)
    oda = _find_oda()
    if oda:
        in_dir = os.path.dirname(os.path.abspath(dwg_path))
        r = subprocess.run([oda, in_dir, out_dir, "ACAD2018", "DXF", "0", "1", "*.dwg"],
                           capture_output=True, text=True, timeout=900)
        if os.path.exists(dxf_path) and os.path.getsize(dxf_path) > 0:
            return dxf_path
        raise DwgConvertError(
            "ODA File Converter لم يُنتج ملف DXF من هذا الملف.\n"
            "تأكد إن الملف سليم وافتحه مرة في AutoCAD لحفظه ثم أعد المحاولة.\n"
            f"تفاصيل الأداة: {(r.stderr or r.stdout or '')[:500]}")

    raise DwgConvertError(
        "الملف بصيغة DWG، والبرنامج بيحتاج DXF للحصر.\n"
        "مفيش محول DWG مثبّت على جهازك. عندك 3 حلول مجانية:\n"
        "  1) الأسهل: افتح اللوحة في AutoCAD واعمل Save As بصيغة DXF (أو أمر DXFOUT)، ثم شغّل الملف الجديد.\n"
        "  2) نزّل ODA File Converter المجاني من https://www.opendesign.com/guestfiles/oda_file_converter\n"
        "     وثبّته، وبعدين شغّل البرنامج تاني — هيكتشفه تلقائيًا ويحوّل لوحده.\n"
        "  3) أو نزّل LibreDWG المجاني (dwg2dxf) وحط ملفه جنب البرنامج في نفس المجلد.\n"
        f"نسخة ملفك: AutoCAD {dwg_version(dwg_path)}")
