# -*- coding: utf-8 -*-
"""استخراج بيانات المعاينة الحية من DXF (بعد تحويل DWG عند الحاجة):
خطوط مصنفة حسب الطبقة (حوائط/أعمدة/سلالم/أبواب/نوافذ/أخرى) + بلوكات الأعمدة،
مرتبة بمجموعات (layers) عشان الواجهة ترسمها متدرجًا مجموعة ورا مجموعة
بالتزامن مع خطوات الوكيل المسؤول عنها في الشات.
"""
import os
from core.dxf_reader import read_dxf
from core.boq import classify_layer

MAX_LINES = 6000  # سقف أمان لحجم الاستجابة


def _agent_for(kind):
    return {
        "wall": "walls", "column": "structure", "stair": "stairs",
        "door": "openings", "window": "openings", "grid": "structure",
        "slab": "finishes", "dim": "review", "text": "review", "other": "survey",
    }.get(kind, "survey")


def extract_preview(dxf_path):
    data = read_dxf(dxf_path)
    # أرقام وأسماء العناصر من المانيفست الموحّد (نفس الأرقام في التصديرات)
    manifest = {}
    try:
        import json as _json
        from core.boq import load_config
        cfgp = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config.json")
        cfg = load_config(cfgp) if os.path.exists(cfgp) else {}
        from core.element_plan import build_element_plan
        plan = build_element_plan(dxf_path, cfg)
        for e in plan["elements"]:
            g = e.get("geometry", {})
            key = None
            if g.get("kind") == "segment":
                key = ("seg", round(g["x1"], 3), round(g["y1"], 3), round(g["x2"], 3), round(g["y2"], 3))
            elif g.get("kind") == "point":
                key = ("pt", round(g["x"], 3), round(g["y"], 3))
            if key:
                manifest[key] = {"id": e["id"], "name": e.get("name", ""), "type": e["type"]}
    except Exception:
        manifest = {}
    groups = {}
    order = []
    for s in data["lines"]:
        kind = classify_layer(s["layer"])
        key = s["layer"] or "0"
        if key not in groups:
            groups[key] = {"layer": key, "kind": kind, "agent": _agent_for(kind), "lines": []}
            order.append(key)
        seg = [round(s["x1"], 3), round(s["y1"], 3), round(s["x2"], 3), round(s["y2"], 3)]
        mkey = ("seg", seg[0], seg[1], seg[2], seg[3])
        mm = manifest.get(mkey, {})
        groups[key]["lines"].append(seg + [mm.get("id", ""), mm.get("name", "")] if mm else seg)
    # بلوكات الأعمدة كنقاط
    cols = []
    for ins in data["inserts"]:
        if classify_layer(ins["layer"]) == "column" or "col" in ins["name"].lower():
            mm = manifest.get(("pt", round(ins["x"], 3), round(ins["y"], 3)), {})
            cols.append([round(ins["x"], 3), round(ins["y"], 3), mm.get("id", ""), mm.get("name", "")] if mm else [round(ins["x"], 3), round(ins["y"], 3)])
    if cols:
        order.append("__columns__")
        groups["__columns__"] = {"layer": "COLUMNS (blocks)", "kind": "column",
                                 "agent": "structure", "points": cols}

    ext = data.get("extents") or [0, 0, 1, 1]
    # اقتطاع آمن عند الحاجة
    total = sum(len(g.get("lines", [])) for g in groups.values())
    truncated = False
    if total > MAX_LINES:
        truncated = True
        budget = MAX_LINES
        for k in order:
            g = groups[k]
            if "lines" in g and len(g["lines"]) > budget:
                g["lines"] = g["lines"][:budget]
            budget -= len(g.get("lines", []))
            if budget <= 0:
                break

    return {
        "file": os.path.basename(dxf_path),
        "extents": [round(float(v), 3) for v in ext],
        "groups": [groups[k] for k in order],
        "counts": {g["layer"]: len(g.get("lines", g.get("points", []))) for g in groups.values()},
        "truncated": truncated,
        "total_lines": total,
    }
