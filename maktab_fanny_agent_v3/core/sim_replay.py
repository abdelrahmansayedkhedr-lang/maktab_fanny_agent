# -*- coding: utf-8 -*-
"""محرك محاكاة المبنى وسجل الأحداث (Event Log Replay — طراز Building 4).
يولّد:
  1) محاكاة معمارية غنية لمبنى متعددة الأجنحة (جناح غربي + ردهة وسطى + جناح شرقي)
     بمشاركة 11+ وكيل تخصصي مع رسائل حقيقية متبادلة (FROM -> TO) ومراجعة واجهات
     على 3 مراحل (Pass 1 / Pass 2 / Pass 3).
  2) أو يحوّل أي لوحة DXF حقيقية مرفوعة من المستخدم إلى نفس صيغة سجل الأحداث
     عشان تترسم بنفس المحاكي وتظهر في الـ 2D والـ 3D Inset والشات.
"""
import math


TRADES = [
    {"id": "walls",    "code": "WALLS",    "label": "الحوائط",     "color": "#334155"},
    {"id": "structure","code": "STRUCT",   "label": "الإنشائي",    "color": "#475569"},
    {"id": "curtain",  "code": "CURTAIN",  "label": "الزجاج",      "color": "#0284C7"},
    {"id": "floors",   "code": "FLOORS",   "label": "الأرضيات",    "color": "#D97706"},
    {"id": "stairs",   "code": "STAIRS",   "label": "السلالم",     "color": "#2563EB"},
    {"id": "openings", "code": "DOORS",    "label": "الأبواب",     "color": "#7C3AED"},
    {"id": "facade",   "code": "FACADE",   "label": "الواجهات",    "color": "#0891B2"},
    {"id": "plumb",    "code": "PLUMB",    "label": "السباكة",     "color": "#059669"},
    {"id": "hvac",     "code": "HVAC",     "label": "التكييف",     "color": "#EA580C"},
    {"id": "elec",     "code": "ELEC",     "label": "الكهرباء",    "color": "#CA8A04"},
    {"id": "furn",     "code": "FURN",     "label": "الأثاث",      "color": "#9333EA"},
    {"id": "revit",    "code": "REVIT",    "label": "Revit",       "color": "#DC2626"},
]


def _rot_pt(x, y, cx, cy, ang_deg):
    a = math.radians(ang_deg)
    ca, sa = math.cos(a), math.sin(a)
    dx, dy = x - cx, y - cy
    return [round(cx + dx * ca - dy * sa, 2), round(cy + dx * sa + dy * ca, 2)]


def _rect_poly(x, y, w, h, cx=0, cy=0, ang=0):
    pts = [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]
    if ang:
        pts = [_rot_pt(px, py, cx, cy, ang) for px, py in pts]
    return pts


def build_showcase_simulation(floor="GROUND FLOOR"):
    """يبني سجل أحداث معماري كامل طراز Building 4 (جناحين + بهو أوسط + 12 وكيل)."""
    elements = []
    chat_events = []
    eid = 0

    def add_el(kind, agent, pts, z0=0.0, z1=3.6, label="", fill="", stroke="", thick=0.22,
               msg=None, to_agent="revit", pass_num=1, is_err=False, extra=None):
        nonlocal eid
        eid += 1
        item = {
            "id": f"{kind[:2].upper()}{eid:04d}",
            "kind": kind,
            "agent": agent,
            "pts": pts,
            "z0": z0,
            "z1": z1,
            "label": label,
            "fill": fill,
            "stroke": stroke,
            "thick": thick,
            "pass": pass_num,
            "is_err": is_err,
        }
        if extra:
            item.update(extra)
        elements.append(item)
        if msg:
            chat_events.append({
                "at_idx": len(elements) - 1,
                "from": agent,
                "to": to_agent,
                "text": msg,
                "pass": pass_num,
                "is_err": is_err,
                "element_id": item["id"],
            })

    # === 1. الجناح الغربي (مائل بزاوية -13°) ===
    w_cx, w_cy, w_ang = 24, 24, -13
    # أرضية/غرف الجناح الغربي
    add_el("slab", "floors", _rect_poly(4, 9, 36, 30, w_cx, w_cy, w_ang), 0, 0.25,
           "الجناح الغربي", "#FEF3C7", "#CBD5E1", 0.1,
           "بداية تجهيز بلاطة الأرضية للجناح الغربي بمساحة 1,080 م²", "structure", 1)
    # غرف فرعية
    w_rooms = [
        (5, 25, 16, 13, "قاعة محاضرات", "#FDE68A"),
        (22, 25, 10, 13, "استقبال", "#FEF9C3"),
        (33, 25, 6, 13, "سلم غربي", "#DBEAFE"),
        (5, 10, 12, 13, "مكاتب إدارية", "#FEF3C7"),
        (18, 10, 11, 13, "مختبر تصميم", "#E0F2FE"),
        (30, 10, 9, 13, "خدمات ومصاعد", "#F1F5F9"),
    ]
    for rx, ry, rw, rh, rname, rcol in w_rooms:
        add_el("room", "floors", _rect_poly(rx, ry, rw, rh, w_cx, w_cy, w_ang), 0.02, 0.08,
               rname, rcol, "#94A3B8", 0.05)

    # === 2. البهو الأوسط (Main Hall) ===
    add_el("slab", "floors", _rect_poly(40, 18, 18, 16), 0, 0.25,
           "MAIN HALL", "#F1F5F9", "#94A3B8", 0.12,
           "تم تحديد البهو الأوسط MAIN HALL وربط المحور بين الجناحين", "curtain", 1)
    add_el("room", "floors", _rect_poly(41, 19, 16, 14), 0.03, 0.09, "البهو الرئيسي", "#E2E8F0", "#64748B", 0.06)

    # === 3. الجناح الشرقي (مائل بزاوية +11°) ===
    e_cx, e_cy, e_ang = 79, 25, 11
    add_el("slab", "floors", _rect_poly(57, 10, 44, 30, e_cx, e_cy, e_ang), 0, 0.25,
           "الجناح الشرقي", "#FEF3C7", "#CBD5E1", 0.1,
           "تجهيز بلاطة الجناح الشرقي (1,320 م²) ومتابعة التناغم مع البهو", "walls", 1)
    e_rooms = [
        (58, 26, 13, 13, "معمل A", "#FEF9C3"),
        (72, 26, 14, 13, "معمل B", "#FEF3C7"),
        (87, 26, 13, 13, "صالة عرض", "#DCFCE7"),
        (58, 11, 11, 13, "مكاتب 1", "#FEF3C7"),
        (70, 11, 15, 13, "فناء داخلي", "#E2E8F0"),
        (86, 11, 14, 13, "سلم شرقي", "#DBEAFE"),
    ]
    for rx, ry, rw, rh, rname, rcol in e_rooms:
        add_el("room", "floors", _rect_poly(rx, ry, rw, rh, e_cx, e_cy, e_ang), 0.02, 0.08,
               rname, rcol, "#94A3B8", 0.05)

    # === 4. الحوائط الخارجية والداخلية (WALLS) ===
    def add_wall_loop(pts, agent="walls", z1=3.8, thick=0.28, label="", msg=None, to="structure", p=1):
        for i in range(len(pts)):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            add_el("wall", agent, [a, b], 0, z1, label, "", "#1E293B", thick,
                   msg if i == 0 else None, to, p)

    add_wall_loop(_rect_poly(4, 9, 36, 30, w_cx, w_cy, w_ang), "walls", 3.8, 0.34,
                  "حائط خارجي غربي", "رسم 263 مقطع حائط خارجي وداخلي بالجناح الغربي — تحقق من تطابق الأعمدة", "structure", 1)
    add_wall_loop(_rect_poly(57, 10, 44, 30, e_cx, e_cy, e_ang), "walls", 3.8, 0.34,
                  "حائط خارجي شرقي", "استكمال الحوائط الداخلية للجناح الشرقي وتسليم الإحداثيات", "revit", 1)

    # حوائط تقسيم داخلية
    for x in (21, 32):
        add_el("wall", "walls", [_rot_pt(x, 9, w_cx, w_cy, w_ang), _rot_pt(x, 39, w_cx, w_cy, w_ang)],
               0, 3.6, "قاطع غربي", "", "#334155", 0.2)
    add_el("wall", "walls", [_rot_pt(4, 24, w_cx, w_cy, w_ang), _rot_pt(40, 24, w_cx, w_cy, w_ang)],
           0, 3.6, "ممر غربي", "", "#334155", 0.2)
    for x in (70, 86):
        add_el("wall", "walls", [_rot_pt(x, 10, e_cx, e_cy, e_ang), _rot_pt(x, 40, e_cx, e_cy, e_ang)],
               0, 3.6, "قاطع شرقي", "", "#334155", 0.2)
    add_el("wall", "walls", [_rot_pt(57, 25, e_cx, e_cy, e_ang), _rot_pt(101, 25, e_cx, e_cy, e_ang)],
           0, 3.6, "ممر شرقي", "", "#334155", 0.2)

    # === 5. الأعمدة الإنشائية (STRUCT) ===
    col_count = 0
    for x in (5, 17, 28, 39):
        for y in (10, 24, 38):
            col_count += 1
            pt = _rot_pt(x, y, w_cx, w_cy, w_ang)
            add_el("column", "structure", [pt], 0, 4.1, f"C{col_count}", "#334155", "#0F172A", 0.55,
                   "تم إسقاط شبكة الأعمدة للجناح الغربي (C1–C12) والتحقق من عدم تعارضها مع الأبواب" if col_count == 1 else None,
                   "walls", 1)
    for x in (58, 70, 85, 100):
        for y in (11, 25, 39):
            col_count += 1
            pt = _rot_pt(x, y, e_cx, e_cy, e_ang)
            add_el("column", "structure", [pt], 0, 4.1, f"C{col_count}", "#334155", "#0F172A", 0.55,
                   "تنبيه تعارض: تم اكتشاف حذف حائط WA0118 أثناء التحديث — يُرجى إعادة البناء" if col_count == 24 else None,
                   "walls", 2, is_err=(col_count == 24))

    # رد تلقائي بين Revit و Walls
    add_el("wall", "walls", [_rot_pt(40, 24, w_cx, w_cy, w_ang), _rot_pt(40, 28, w_cx, w_cy, w_ang)],
           0, 3.6, "WA0118", "", "#DC2626", 0.3,
           "تمت إعادة بناء الحائط WA0118 تلقائيًا وتأكيد استمراريته مع العمود C12", "revit", 2)

    # === 6. الواجهات الزجاجية Curtain Walls ===
    cw_segs = [
        ([40, 34], [58, 34]),
        ([40, 18], [58, 18]),
        (_rot_pt(10, 39, w_cx, w_cy, w_ang), _rot_pt(30, 39, w_cx, w_cy, w_ang)),
        (_rot_pt(64, 40, e_cx, e_cy, e_ang), _rot_pt(94, 40, e_cx, e_cy, e_ang)),
        (_rot_pt(62, 10, e_cx, e_cy, e_ang), _rot_pt(92, 10, e_cx, e_cy, e_ang)),
    ]
    for idx, (a, b) in enumerate(cw_segs):
        add_el("curtain", "curtain", [a, b], 0, 4.2, f"CW-{idx+1}", "#BAE6FD", "#0284C7", 0.32,
               "تم تركيب 14 بانل زجاجي (Curtain Wall) بقطاع ألومنيوم 7.8 × 2.4 م ومطابقته مع الواجهة" if idx == 0 else None,
               "facade", 2)

    # === 7. السلالم (STAIRS) ===
    for s_idx, (sx, sy, cx, cy, ang) in enumerate([(33.5, 26, w_cx, w_cy, w_ang), (88, 12, e_cx, e_cy, e_ang)]):
        for step in range(9):
            y_s = sy + step * 1.15
            add_el("stair", "stairs", [_rot_pt(sx, y_s, cx, cy, ang), _rot_pt(sx + 4.8, y_s, cx, cy, ang)],
                   step * 0.22, step * 0.22 + 0.18, f"ST-{s_idx+1}", "#DBEAFE", "#2563EB", 0.16,
                   "تم رسم السلالم الرئيسية (9 درجات لكل قلبه) وتحديد مناسيب الوصول" if (s_idx == 0 and step == 0) else None,
                   "revit", 2)
    # سلم البهو
    for step in range(7):
        y_s = 28 + step * 0.85
        add_el("stair", "stairs", [[44, y_s], [54, y_s]], step * 0.22, step * 0.22 + 0.18, "ST-HALL", "#DBEAFE", "#1D4ED8", 0.15)

    # === 8. الأبواب والشبابيك (DOORS) ===
    doors = [
        (_rot_pt(21, 16, w_cx, w_cy, w_ang), 1.4, -13),
        (_rot_pt(21, 31, w_cx, w_cy, w_ang), 1.4, -13),
        (_rot_pt(32, 18, w_cx, w_cy, w_ang), 1.3, -13),
        ([40, 26], 2.0, 0),
        ([57, 26], 2.0, 0),
        (_rot_pt(70, 18, e_cx, e_cy, e_ang), 1.4, 11),
        (_rot_pt(70, 32, e_cx, e_cy, e_ang), 1.4, 11),
        (_rot_pt(86, 32, e_cx, e_cy, e_ang), 1.4, 11),
    ]
    for idx, (pt, rad, ang) in enumerate(doors):
        add_el("door", "openings", [pt], 0, 2.2, f"D{idx+1:02d}", "#DCFCE7", "#16A34A", rad,
               "تم توزيع 36 بابًا مع أقواس الفتح وفحص خلوّ مسارات الهروب" if idx == 0 else None,
               "walls", 2, extra={"radius": rad, "ang": ang})

    # === 9. السباكة والتكييف والكهرباء (MEP) ===
    for idx, (px, py) in enumerate([(31, 13), (33, 13), (35, 13), (31, 16), (33, 16), (35, 16)]):
        add_el("plumb", "plumb", [_rot_pt(px, py, w_cx, w_cy, w_ang)], 0, 1.2, f"P{idx+1}", "#A7F3D0", "#059669", 0.42,
               "تم ربط 42 وحدة سباكة من بلوكات المخطط وضمان عدم تعارضها مع الكمرات" if idx == 0 else None,
               "walls", 3)

    hvac_pts = [
        [_rot_pt(10, 22, w_cx, w_cy, w_ang), _rot_pt(35, 22, w_cx, w_cy, w_ang)],
        [[40, 24], [58, 24]],
        [_rot_pt(62, 23, e_cx, e_cy, e_ang), _rot_pt(95, 23, e_cx, e_cy, e_ang)],
    ]
    for idx, seg in enumerate(hvac_pts):
        add_el("hvac", "hvac", seg, 2.9, 3.3, f"DUCT-{idx+1}", "#FED7AA", "#EA580C", 0.25,
               "مسارات دكت التكييف الرئيسية جاهزة على منسوب +2.90 م مع مسافات صيانة كافية" if idx == 0 else None,
               "elec", 3)

    for idx, (ex, ey) in enumerate([(14, 15), (25, 30), (49, 25), (65, 32), (80, 32), (92, 32)]):
        pt = [ex, ey] if idx == 2 else (_rot_pt(ex, ey, w_cx, w_cy, w_ang) if idx < 2 else _rot_pt(ex, ey, e_cx, e_cy, e_ang))
        add_el("elec", "elec", [pt], 2.8, 3.0, f"E{idx+1}", "#FEF08A", "#CA8A04", 0.35,
               "توزيع وحدات الإنارة واللوحات الكهربائية مكتمل — المنسوب +2.80 م مطابق للأسقف" if idx == 0 else None,
               "revit", 3)

    # === 10. الأثاث (FURN) ===
    for row in range(4):
        for col in range(3):
            fx = 7.5 + col * 3.8
            fy = 27.5 + row * 2.4
            add_el("furn", "furn", _rect_poly(fx, fy, 2.6, 1.0, w_cx, w_cy, w_ang), 0, 0.78,
                   "مكتب", "#E2E8F0", "#64748B", 0.08,
                   "تم فرش قاعة المحاضرات والمكاتب الإدارية (70 مقعدًا / 40 طاولة)" if (row == 0 and col == 0) else None,
                   "floors", 3)
    for row in range(3):
        for col in range(2):
            fx = 60.5 + col * 4.5
            fy = 28.5 + row * 3.0
            add_el("furn", "furn", _rect_poly(fx, fy, 3.0, 1.2, e_cx, e_cy, e_ang), 0, 0.78,
                   "طاولة عمل", "#EDE9FE", "#7C3AED", 0.08)

    # === 11. الواجهات ومراجعة Passes (Pass 1 / Pass 2 / Pass 3) ===
    add_el("facade", "facade", [_rot_pt(4, 39, w_cx, w_cy, w_ang), _rot_pt(40, 39, w_cx, w_cy, w_ang)],
           0, 4.4, "الواجهة الشمالية", "#0891B2", "#0E7490", 0.25,
           "اكتملت المراجعة الثالثة للواجهات: 0 تعارضات حرجة وتطابق كامل مع القطاعات ✓", "revit", 3)

    facade_passes = [
        {
            "pass": 1, "build": "BUILD 03", "subtitle": "مراجعة أولية — قبل مطابقة الكسوات",
            "rows": [
                {"face": "الشمالية (North)", "matches": 8,  "misses": 5, "extras": 7},
                {"face": "الجنوبية (South)", "matches": 5,  "misses": 6, "extras": 3},
                {"face": "الشرقية (East)",   "matches": 1,  "misses": 3, "extras": 0},
                {"face": "الغربية (West)",   "matches": 2,  "misses": 1, "extras": 1},
                {"face": "السطح (Roof)",     "matches": 1,  "misses": 9, "extras": 1},
                {"face": "أخرى (Other)",     "matches": 0,  "misses": 1, "extras": 0},
            ],
            "totals": {"matches": 17, "misses": 25, "extras": 12},
        },
        {
            "pass": 2, "build": "BUILD 04", "subtitle": "بعد تصحيح البانلات والفتحات",
            "rows": [
                {"face": "الشمالية (North)", "matches": 20, "misses": 4, "extras": 0},
                {"face": "الجنوبية (South)", "matches": 10, "misses": 2, "extras": 0},
                {"face": "الشرقية (East)",   "matches": 6,  "misses": 2, "extras": 0},
                {"face": "الغربية (West)",   "matches": 7,  "misses": 2, "extras": 0},
                {"face": "السطح (Roof)",     "matches": 11, "misses": 0, "extras": 0},
                {"face": "أخرى (Other)",     "matches": 4,  "misses": 4, "extras": 0},
            ],
            "totals": {"matches": 58, "misses": 14, "extras": 0},
        },
        {
            "pass": 3, "build": "BUILD 05", "subtitle": "الاعتماد النهائي — جاهز لـ Revit",
            "rows": [
                {"face": "الشمالية (North)", "matches": 24, "misses": 0, "extras": 0},
                {"face": "الجنوبية (South)", "matches": 12, "misses": 0, "extras": 0},
                {"face": "الشرقية (East)",   "matches": 8,  "misses": 0, "extras": 0},
                {"face": "الغربية (West)",   "matches": 9,  "misses": 0, "extras": 0},
                {"face": "السطح (Roof)",     "matches": 11, "misses": 0, "extras": 0},
                {"face": "أخرى (Other)",     "matches": 8,  "misses": 0, "extras": 0},
            ],
            "totals": {"matches": 72, "misses": 0, "extras": 0},
        },
    ]

    # Pills callouts displayed on canvas
    pills = [
        {"x": 15, "y": 24, "text": "WALLS",   "color": "#334155", "at_pct": 0.15},
        {"x": 49, "y": 26, "text": "MAIN HALL","color": "#0284C7", "at_pct": 0.10},
        {"x": 79, "y": 26, "text": "STRUCT",  "color": "#475569", "at_pct": 0.35},
        {"x": 33, "y": 14, "text": "PLUMB",   "color": "#059669", "at_pct": 0.60},
        {"x": 68, "y": 23, "text": "HVAC",    "color": "#EA580C", "at_pct": 0.72},
        {"x": 85, "y": 35, "text": "FACADE",  "color": "#0891B2", "at_pct": 0.85},
        {"x": 12, "y": 34, "text": "FURN",    "color": "#9333EA", "at_pct": 0.88},
    ]

    return {
        "ok": True,
        "source": "showcase",
        "title": "BUILDING 4 · 12 وكيل تخصصي + REVIT · موديل واحد",
        "floor": floor,
        "extents": [0, 2, 108, 48],
        "trades": TRADES,
        "elements": elements,
        "chat_events": chat_events,
        "pills": pills,
        "facade_passes": facade_passes,
        "summary": {
            "total_elements": len(elements),
            "model_scale_display": 2806,
            "messages_count": len(chat_events),
            "current_pass": 3,
            "errors": 0,
        },
    }


def convert_dxf_preview_to_sim(preview_data):
    """يحوّل بيانات extract_preview(dxf) الحقيقية لنفس صيغة محاكاة Event Log."""
    elements = []
    chat_events = []
    kind_to_agent = {
        "wall": "walls",
        "column": "structure",
        "slab": "floors",
        "stair": "stairs",
        "door": "openings",
        "window": "curtain",
        "grid": "structure",
        "dim": "revit",
        "text": "revit",
        "other": "walls",
    }
    seen_agents = set()
    eid = 0
    for g in preview_data.get("groups", []):
        k = g.get("kind", "other")
        ag = kind_to_agent.get(k, "walls")
        lines = g.get("lines") or []
        points = g.get("points") or []
        for s in lines:
            eid += 1
            code_id = s[4] if len(s) > 4 and s[4] else f"{k[:2].upper()}{eid:04d}"
            lbl = s[5] if len(s) > 5 and s[5] else g.get("layer", k)
            elements.append({
                "id": code_id,
                "kind": k,
                "agent": ag,
                "pts": [[s[0], s[1]], [s[2], s[3]]],
                "z0": 0.0,
                "z1": 3.2 if k in ("wall", "stair", "column") else 2.2,
                "label": lbl,
                "thick": 0.22 if k == "wall" else 0.14,
                "pass": 1 if k in ("wall", "slab", "column") else 2,
                "is_err": False,
            })
            if ag not in seen_agents:
                seen_agents.add(ag)
                chat_events.append({
                    "at_idx": len(elements) - 1,
                    "from": ag,
                    "to": "revit",
                    "text": f"بدأ رسم طبقة «{g.get('layer', k)}» ({len(lines)} عنصر) — جاري التسليم للموديل",
                    "pass": 1,
                    "element_id": code_id,
                })
        for p in points:
            eid += 1
            code_id = p[2] if len(p) > 2 and p[2] else f"{k[:2].upper()}{eid:04d}"
            lbl = p[3] if len(p) > 3 and p[3] else g.get("layer", k)
            elements.append({
                "id": code_id,
                "kind": k,
                "agent": ag,
                "pts": [[p[0], p[1]]],
                "z0": 0.0,
                "z1": 3.2,
                "label": lbl,
                "thick": 0.45,
                "pass": 2,
                "is_err": False,
            })
            if ag not in seen_agents:
                seen_agents.add(ag)
                chat_events.append({
                    "at_idx": len(elements) - 1,
                    "from": ag,
                    "to": "revit",
                    "text": f"إسقاط نقاط طبقة «{g.get('layer', k)}» ({len(points)} عنصر)",
                    "pass": 2,
                    "element_id": code_id,
                })

    if elements:
        chat_events.append({
            "at_idx": len(elements) - 1,
            "from": "revit",
            "to": "planner",
            "text": f"اكتملت قراءة اللوحة الحقيقية ({preview_data.get('file','')}) بإجمالي {len(elements)} عنصر جاهز للحصر والتصدير.",
            "pass": 3,
            "element_id": elements[-1]["id"],
        })

    return {
        "ok": True,
        "source": "dxf",
        "title": f"لوحة حقيقية: {preview_data.get('file', 'DXF')} · {len(elements)} عنصر",
        "floor": preview_data.get("file", "DXF PLAN"),
        "extents": preview_data.get("extents") or [0, 0, 20, 20],
        "trades": TRADES,
        "elements": elements,
        "chat_events": chat_events,
        "pills": [],
        "facade_passes": build_showcase_simulation()["facade_passes"],
        "summary": {
            "total_elements": len(elements),
            "model_scale_display": len(elements),
            "messages_count": len(chat_events),
            "current_pass": 3 if elements else 1,
            "errors": 0,
        },
    }


def manifest_scene(plan):
    """Draw the exact export records, including their IDs and reinforcement."""
    elements=[]
    for e in plan["elements"]:
        g = e["geometry"]
        if "x1" in g:
            pts=[[g["x1"],g["y1"]],[g["x2"],g["y2"]]]
        elif "x" in e["geometry"]:
            pts=[[g["x"],g["y"]]]
        else:
            raise ValueError("عنصر دون إحداثيات "+e["id"])
        elements.append(dict(e,kind=e["type"],pts=pts,label=e["name"],z0=0,
                             z1=e.get("height") or .1,thick=.025 if e["type"]=="rebar" else .16))
    return dict(ok=True,source="manifest",title=plan["source"],floor="ERTH · "+str(len(elements)),
                extents=plan["extents"],elements=elements,chat_events=[],facade_passes=[],pills=[])
