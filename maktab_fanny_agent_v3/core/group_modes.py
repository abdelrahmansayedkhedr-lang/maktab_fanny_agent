# -*- coding: utf-8 -*-
"""قوالب تنسيق المجموعة (زي Pachat وأفضل):
  leader      : قائد يوزّع المهام على الفريق المناسب
  mention     : اللي يتنده عليه بـ @ بس هو اللي يرد
  exec_review : منفّذ ينفّذ ومراجع يتحقق من شغله
  sequential  : تسلسلي خطوة بخطوة (كل وكيل يسلّم للي بعده بـ @)
  round_table : غرفة نقاش مفتوحة — الوكلاء يردوا على بعض ويراجعوا شغل بعض
"""

MODES = {
    "leader": "قائد يوزّع المهام",
    "mention": "@mention فقط",
    "exec_review": "منفّذ + مراجع",
    "sequential": "تسلسلي خطوة بخطوة",
    "round_table": "نقاش جماعي (الكل يكلم بعض)",
}


def pick_agents(message, mode, roster_ids, mentioned=None):
    """يقرر ترتيب الوكلاء اللي هيردوا حسب الرسالة + القالب."""
    active = [a for a in (roster_ids or [])]
    ment = [m for m in (mentioned or []) if m in active]
    if mode == "mention":
        return list(ment)
    if mode == "leader":
        if ment:
            return list(ment)
        # Leader first, then pick domain-relevant agents mentioned implicitly
        picked = active[:1]
        low = (message or "").lower()
        keyword_map = [
            (("حصر", "كميات", "مقايس", "survey", "boq", "لوحة", "dxf", "dwg"), "survey"),
            (("حائط", "حوائط", "wall"), "walls"),
            (("عمود", "أعمدة", "إنشائي", "خرسان", "struct", "column", "slab"), "structure"),
            (("واجهة", "واجهات", "زجاج", "curtain", "facade"), "facade"),
            (("سلم", "سلالم", "درج", "stair"), "stairs"),
            (("باب", "أبواب", "شباك", "شبابيك", "door", "window"), "openings"),
            (("سباك", "مياه", "صرف", "plumb"), "plumb"),
            (("تكييف", "hvac", "دكت"), "hvac"),
            (("كهرب", "إنارة", "elec"), "elec"),
            (("أثاث", "فرش", "furn"), "furn"),
            (("سعر", "تسعير", "تكلف", "price"), "pricing"),
            (("راجع", "مراجع", "تعارض", "فحص", "review", "clash"), "review"),
            (("revit", "ريفيت", "موديل"), "revit"),
            (("autocad", "كاد", "cad"), "cad"),
            (("asd", "تسليح", "حديد", "rebar"), "asd"),
        ]
        for kws, aid in keyword_map:
            if aid in active and aid not in picked and any(k in low for k in kws):
                picked.append(aid)
        if len(picked) == 1 and "review" in active and "review" not in picked:
            picked.append("review")
        return picked[:5]
    if mode == "exec_review":
        if len(ment) >= 2:
            return ment[:2]
        if len(ment) == 1:
            second = "review" if ("review" in active and ment[0] != "review") else next((x for x in active if x != ment[0]), None)
            return [ment[0]] + ([second] if second else [])
        return active[:2] if len(active) >= 2 else active
    if mode == "sequential":
        return list(ment or active[:6])
    if mode == "round_table":
        if ment:
            return list(ment)
        core = [a for a in ("planner", "walls", "structure", "facade", "revit", "review") if a in active]
        return core if core else active[:5]
    return list(ment or active[:1])
