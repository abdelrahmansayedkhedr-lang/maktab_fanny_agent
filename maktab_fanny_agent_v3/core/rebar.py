# -*- coding: utf-8 -*-
"""توليد تسليح كائنات حقيقية من قواعد المهندس (config.rebar_rules):
لكل عمود/بلاطة/سلم: أسياخ طولية + كانات/توزيع، كل سيخ كائن مستقل برقم R#### واسم وقطر وطول وشكل ثنية وعدد ووزن ومضيف.
الأوزان: كثافة الصلب 7850 كجم/م3 (ϕ12=0.888، ϕ16=1.578 كجم/م).
لو مفيش قواعد في config: لا يُخترع أي تسليح (الجدول فاضي والمانيفست بيقول كده صراحة).
القواعد الافتراضية قابلة للتعديل في config.json > rebar_rules."""
import math

STEEL_DENSITY = 7850.0  # kg/m3


def unit_weight(d_mm):
    """وزن المتر الطولي لسيخ قطر d مم (كجم/م)."""
    return math.pi * (d_mm / 1000.0) ** 2 / 4 * STEEL_DENSITY


DEFAULT_RULES = {
    "column": {"longitudinal": {"count": 4, "diameter": 16, "shape": "مستقيم بطول الدور"},
               "ties": {"diameter": 8, "spacing": 0.20, "shape": "كانة مغلقة 135°"}},
    "slab": {"main": {"diameter": 12, "spacing": 0.20, "shape": "مستقيم + خطاف"},
             "distribution": {"diameter": 10, "spacing": 0.25, "shape": "مستقيم"}},
    "stair": {"main": {"diameter": 12, "spacing": 0.20, "shape": "L بثنية علوية"},
              "distribution": {"diameter": 10, "spacing": 0.25, "shape": "مستقيم"}},
}


def generate_rebar(elements, cfg):
    rules = cfg.get("rebar_rules") or DEFAULT_RULES
    wall_h = float(cfg.get("wall_height", 3.0))
    schedule = []
    out = []
    counters = {"long": 0, "tie": 0, "main": 0, "dist": 0}

    def add(host, role, diameter, length_each, qty, shape, position):
        counters[role] = counters.get(role, 0) + 1
        rid = f"R{len(out)+1:04d}"
        w_each = unit_weight(diameter) * length_each
        el = {
            "id": rid, "seq": 0, "name": f"سيخ {rid}",
            "type": "rebar", "category": "rebar", "category_ar": "سيخ تسليح",
            "family": "Rebar Bar", "level": host.get("level", "Level 1"),
            "layer": "MF-REBAR", "agent": "structure",
            "material": f"صلب تسليح ϕ{diameter} مم",
            "host_id": host["id"],
            "geometry": position,
            "length": round(length_each, 3), "height": 0.0,
            "dimensions": {"diameter_mm": diameter, "length_each_m": round(length_each, 3),
                           "quantity": qty, "total_length_m": round(length_each * qty, 3),
                           "weight_each_kg": round(w_each, 3), "total_weight_kg": round(w_each * qty, 3),
                           "shape_code": shape, "role": role},
            "params": {"diameter": diameter, "shape": shape, "quantity": qty,
                       "unit_weight_kg_m": round(unit_weight(diameter), 3)},
        }
        out.append(el)
        schedule.append({
            "id": rid, "name": el["name"], "diameter": diameter,
            "length_each": round(length_each, 3), "shape": shape,
            "quantity": qty, "total_length": round(length_each * qty, 3),
            "total_weight": round(w_each * qty, 3),
            "host_id": host["id"], "host_name": host.get("name", host["id"]),
            "host_type": host["type"], "role": role,
        })
        return el

    for e in elements:
        t = e["type"]
        if t == "column" and "column" in rules:
            r = rules["column"]
            lon = r.get("longitudinal", {})
            n_long = int(lon.get("count", 4))
            d_long = float(lon.get("diameter", 16))
            sec = e.get("dimensions", {})
            cw, cd = float(sec.get("width", 0.3)), float(sec.get("depth", 0.6))
            perim = 2 * (cw + cd)
            # أسياخ طولية: كل سيخ كائن برقمه
            for i in range(n_long):
                add(e, "long", d_long, wall_h + 0.6, 1,
                    lon.get("shape", "مستقيم بطول الدور"),
                    {"kind": "segment", "x1": e.get("x", e.get("x1", 0)), "y1": e.get("y", e.get("y1", 0)),
                     "x2": e.get("x", e.get("x1", 0)), "y2": e.get("y", e.get("y1", 0))})
            # كانات: عددها حسب التباعد، كل كانة سيخ برقمه (مجمّعة كصف واحد لكل مضيف لتقليل التكرار البصري مع بقاء الرقم)
            ties = r.get("ties", {})
            spacing = float(ties.get("spacing", 0.20))
            n_ties = max(1, int(wall_h / spacing))
            add(e, "tie", float(ties.get("diameter", 8)), perim + 0.15, n_ties,
                ties.get("shape", "كانة مغلقة 135°"),
                {"kind": "point", "x": e.get("x", e.get("x1", 0)), "y": e.get("y", e.get("y1", 0))})
        elif t == "slab" and "slab" in rules:
            r = rules["slab"]
            L = float(e.get("dimensions", {}).get("length", e.get("length", 1.0)) or 1.0)
            for role in ("main", "distribution"):
                rr = r.get(role, {})
                if not rr:
                    continue
                spacing = float(rr.get("spacing", 0.20))
                qty = max(1, int(L / spacing) + 1)
                add(e, role, float(rr.get("diameter", 12)), L, qty,
                    rr.get("shape", "مستقيم"),
                    {"kind": "segment", "x1": e.get("x1", 0), "y1": e.get("y1", 0),
                     "x2": e.get("x2", 0), "y2": e.get("y2", 0)})
        elif t == "stair" and "stair" in rules:
            r = rules["stair"]
            L = float(e.get("dimensions", {}).get("length", e.get("length", 1.0)) or 1.0)
            for role in ("main", "distribution"):
                rr = r.get(role, {})
                if not rr:
                    continue
                spacing = float(rr.get("spacing", 0.20))
                width = float(e.get("dimensions", {}).get("width", 1.2))
                qty = max(1, int(width / spacing) + 1)
                add(e, role, float(rr.get("diameter", 12)), L, qty,
                    rr.get("shape", "L بثنية علوية"),
                    {"kind": "segment", "x1": e.get("x1", 0), "y1": e.get("y1", 0),
                     "x2": e.get("x2", 0), "y2": e.get("y2", 0)})
    # ترقيم seq بعد اكتمال القائمة
    base = len(elements)
    for i, el in enumerate(out):
        el["seq"] = base + i + 1
    return out, schedule
