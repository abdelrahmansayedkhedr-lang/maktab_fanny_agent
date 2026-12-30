# -*- coding: utf-8 -*-
"""مانيفست عناصر موحّد (Single Source of Truth):
كل عنصر كائن حقيقي له: رقم فريد (id)، اسم، تصنيف، عائلة/نوع، مستوى (level)،
أبعاد وهندسة، مادة، عنصر مضيف (إن وجد)، وبارامترات كاملة.
نفس الأرقام والأسماء تظهر بنفس الصورة في: المحاكاة الحية، DXF (بلوكات+ATTRIB)،
DWG عبر AutoCAD COM، Revit (إضافة/pyRevit)، ASD، IFC، STL، Excel، PDF.
التسليح يُولّد ككائنات مستقلة بأرقامها الخاصة (R####) من core/rebar.py
حسب قواعد المهندس في config.json (rebar_rules) — لا يُخترع تسليح من فراغ.
"""
import math, os
from core.dxf_reader import read_dxf
from core.boq import classify_layer

TYPE_BY_KIND = {
    "wall": "wall", "column": "column", "stair": "stair",
    "door": "door", "window": "window", "grid": "grid",
    "slab": "slab", "dim": "dimension", "text": "annotation", "other": "line",
}

AGENT_BY_KIND = {
    "wall": "walls", "column": "structure", "stair": "stairs",
    "door": "openings", "window": "openings", "grid": "structure",
    "slab": "finishes", "dim": "review", "text": "review", "other": "survey",
}

CATEGORY_AR = {
    "wall": "حائط", "column": "عمود", "stair": "سلم/درجة", "door": "باب",
    "window": "شباك", "grid": "محور", "slab": "بلاطة/سقف", "dimension": "بعد",
    "annotation": "ملحوظة", "line": "خط", "rebar": "سيخ تسليح", "beam": "كمرة",
}

FAMILY_BY_TYPE = {
    "wall": "Basic Wall", "column": "Structural Column", "slab": "Floor",
    "stair": "Stair Run", "door": "Single-Flush Door", "window": "Fixed Window",
    "rebar": "Rebar Bar", "beam": "Structural Framing",
}


def _name_for(prefix, kind, n):
    ar = CATEGORY_AR.get(kind, kind)
    return f"{ar} {prefix}{n:03d}"


def _host_id(elements, x, y):
    """أقرب عنصر مضيف (عمود/حائط/بلاطة) لموقع ما — للتسليح والفتحات."""
    best, bd = None, 1e18
    for e in elements:
        if e["type"] not in ("column", "wall", "slab", "stair"):
            continue
        if "x" in e:
            d = math.hypot(e["x"] - x, e["y"] - y)
        else:
            mx, my = (e["x1"] + e["x2"]) / 2, (e["y1"] + e["y2"]) / 2
            d = math.hypot(mx - x, my - y)
        if d < bd:
            bd, best = d, e["id"]
    return best


def build_element_plan(dxf_path, cfg=None):
    cfg = cfg or {}
    wall_h = float(cfg.get("wall_height", 3.0))
    wall_t = float(cfg.get("wall_thickness", 0.20))
    col_sec = cfg.get("column_section", [0.3, 0.6])
    slab_t = float(cfg.get("slab_thickness", 0.25))
    level_name = cfg.get("default_level", "Level 1")
    materials = cfg.get("materials", {})
    data = read_dxf(dxf_path)
    elements = []
    counters = {}

    def next_num(typ):
        counters[typ] = counters.get(typ, 0) + 1
        return counters[typ]

    for s in data["lines"]:
        kind = classify_layer(s["layer"])
        typ = TYPE_BY_KIND.get(kind, "line")
        n = next_num(typ)
        length = math.hypot(s["x2"] - s["x1"], s["y2"] - s["y1"])
        if typ == "wall":
            dims = {"length": round(length, 3), "height": wall_h, "thickness": wall_t}
            mat = materials.get("wall", "طوب أحمر + مونة")
        elif typ == "column":
            dims = {"length": round(length, 3), "height": wall_h,
                    "width": float(col_sec[0]), "depth": float(col_sec[1])}
            mat = materials.get("column", "خرسانة مسلحة C30")
        elif typ == "stair":
            dims = {"length": round(length, 3), "riser": 0.175, "going": 0.28, "width": 1.2}
            mat = materials.get("stair", "خرسانة مسلحة")
        elif typ == "slab":
            dims = {"length": round(length, 3), "thickness": slab_t}
            mat = materials.get("slab", "خرسانة مسلحة C30")
        elif typ == "door":
            dims = {"length": round(length, 3), "width": 0.9, "height": 2.1}
            mat = materials.get("door", "خشب طبيعي")
        elif typ == "window":
            dims = {"length": round(length, 3), "width": round(length, 3), "height": 1.5, "sill": 0.9}
            mat = materials.get("window", "ألوميتال + زجاج")
        else:
            dims = {"length": round(length, 4)}
            mat = ""
        elements.append({
            "id": f"{typ[:2].upper()}{n:04d}",
            "seq": len(elements) + 1,
            "name": _name_for(typ[:2].upper(), typ, n),
            "type": typ,
            "category": typ,
            "category_ar": CATEGORY_AR.get(typ, typ),
            "family": FAMILY_BY_TYPE.get(typ, "Generic"),
            "level": level_name,
            "layer": s["layer"],
            "agent": AGENT_BY_KIND.get(kind, "survey"),
            "material": mat,
            "host_id": "",
            "geometry": {"kind": "segment", "x1": round(s["x1"], 4), "y1": round(s["y1"], 4),
                         "x2": round(s["x2"], 4), "y2": round(s["y2"], 4)},
            # توافق خلفي مع المحاكاة والجسور القديمة
            "x1": round(s["x1"], 4), "y1": round(s["y1"], 4),
            "x2": round(s["x2"], 4), "y2": round(s["y2"], 4),
            "length": round(length, 4),
            "height": wall_h if kind in ("wall", "column", "stair") else 0.0,
            "dimensions": dims,
            "params": {"source_layer": s["layer"]},
        })
    for ins in data["inserts"]:
        kind = classify_layer(ins["layer"])
        if kind == "other" and "col" in ins["name"].lower():
            kind = "column"
        typ = TYPE_BY_KIND.get(kind, "line")
        n = next_num(typ)
        if typ == "column":
            dims = {"width": float(col_sec[0]), "depth": float(col_sec[1]), "height": wall_h}
            mat = materials.get("column", "خرسانة مسلحة C30")
        elif typ == "door":
            dims = {"width": 0.9, "height": 2.1}
            mat = materials.get("door", "خشب طبيعي")
        elif typ == "window":
            dims = {"width": 1.2, "height": 1.5, "sill": 0.9}
            mat = materials.get("window", "ألوميتال + زجاج")
        else:
            dims, mat = {}, ""
        elements.append({
            "id": f"{typ[:2].upper()}{n:04d}",
            "seq": len(elements) + 1,
            "name": _name_for(typ[:2].upper(), typ, n),
            "type": typ,
            "category": typ,
            "category_ar": CATEGORY_AR.get(typ, typ),
            "family": FAMILY_BY_TYPE.get(typ, "Generic"),
            "level": level_name,
            "layer": ins["layer"], "block": ins["name"],
            "agent": AGENT_BY_KIND.get(kind, "survey"),
            "material": mat,
            "host_id": "",
            "geometry": {"kind": "point", "x": round(ins["x"], 4), "y": round(ins["y"], 4),
                         "sx": ins.get("sx", 1.0), "sy": ins.get("sy", 1.0), "rot": ins.get("rot", 0.0)},
            "x": round(ins["x"], 4), "y": round(ins["y"], 4),
            "sx": ins.get("sx", 1.0), "sy": ins.get("sy", 1.0), "rot": ins.get("rot", 0.0),
            "height": wall_h if kind == "column" else 0.0,
            "length": 0.0,
            "dimensions": dims,
            "params": {"source_layer": ins["layer"], "source_block": ins["name"]},
        })
    # العنصر المضيف للفتحات (أقرب حائط)
    for e in elements:
        if e["type"] in ("door", "window"):
            gx = e.get("x", (e.get("x1", 0) + e.get("x2", 0)) / 2)
            gy = e.get("y", (e.get("y1", 0) + e.get("y2", 0)) / 2)
            e["host_id"] = _host_id(elements, gx, gy) or ""

    # التسليح: كائنات مستقلة بأرقام R#### من قواعد المهندس (config.rebar_rules)
    try:
        from core.rebar import generate_rebar
        rebar_elements, rebar_schedule = generate_rebar(elements, cfg)
        elements.extend(rebar_elements)
    except Exception:
        rebar_schedule = []

    counts = {}
    for e in elements:
        counts[e["type"]] = counts.get(e["type"], 0) + 1
    return {
        "source": os.path.basename(dxf_path),
        "units": "meters", "insunits":data.get("insunits",0), "unit_to_m":data.get("unit_to_m",1),
        "wall_height": wall_h,
        "default_level": level_name,
        "elements": elements,
        "rebar_schedule": rebar_schedule,
        "counts": counts,
        "extents": data.get("extents"),
        "manifest_version": 2,
    }
