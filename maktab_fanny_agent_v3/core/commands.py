"""Local project commands. Match the full request before scheduling any work."""

import re


def parse_command(text):
    q = re.sub(r"[\u064b-\u065fـ]", "", text.lower()).translate(
        str.maketrans("أإآة", "اااه")
    )
    q = " ".join(q.split()).strip("!.؟? ")
    q = re.sub(r"^(?:لو سمحت |من فضلك )?(?:عايزك |ممكن )?", "", q)
    if re.fullmatch(r"(?:شغل|تشغيل|ابدا|اعرض) (?:المحاكاه|محاكاه)|play", q):
        return "play"
    if re.fullmatch(r"(?:وقف|اوقف|ايقاف) المحاكاه|pause", q):
        return "pause"
    if q in ("خطوه", "خطوه واحده", "step"):
        return "step"
    if q in ("اعد المحاكاه", "اعاده المحاكاه", "replay"):
        return "restart"
    if re.fullmatch(
        r"(?:احسب |اعرض |ما هو |كام )?(?:اجمالي )?طول (?:الحوائط|الجدران)(?: كام)?", q
    ):
        return "length"
    for kind, noun in {
        "column": "اعمده|عمود",
        "wall": "حوائط|حائط|جدران",
        "door": "ابواب|باب",
        "window": "شبابيك|نوافذ|شباك|نافذه",
    }.items():
        if re.fullmatch(
            rf"(?:احسب |اعرض )?(?:عدد |كام |كم |كم عدد |ما عدد )(?:ال)?(?:{noun})(?: في اللوحه| كام)?",
            q,
        ):
            return "count:" + kind
    if re.fullmatch(
        r"(?:اعمل |نفذ )?(?:حصر وتسعير|احصر وسعر|احصر اللوحه وسعرها)(?: لوحه| اللوحه| الملف)?",
        q,
    ):
        return "boq"
    if re.fullmatch(
        r"(?:@survey )?(?:اعمل |نفذ |شغل |احسب )?(?:احصر|حصر|الحصر|مقايسه|المقايسه|boq)(?: كميات| الكميات)?(?: للوحه| اللوحه| الملف)?(?: و(?:المقايسه|مقايسه))?",
        q,
    ):
        return "boq"
    fmt = re.fullmatch(
        r"(?:صدر|تصدير|اعمل|طلع|export) (?:اللوحه |الملف |ملف )?(?:بصيغه )?(.+)", q
    )
    if fmt:
        target = fmt[1]
        if target in ("word", "excel", "اكسل", "وورد", "xlsx", "حصر excel"):
            return "boq"
        kind = {
            "pdf": "pdf",
            "ifc": "ifc",
            "stl": "stl",
            "dxf": "model",
            "سيكشن": "section",
            "قطاع dxf": "section",
            "section": "section",
            "حزمه revit": "revit_pkg",
            "جدول التسليح": "rebar_xlsx",
            "تسليح excel": "rebar_xlsx",
            "excel تسليح": "rebar_xlsx",
        }.get(target)
        if kind:
            return "export:" + kind
