# -*- coding: utf-8 -*-
"""حصر الكميات: مباني، دهانات، خرسانة أعمدة وسقف، أبواب ونوافذ — بمقايسة اختيارية."""
import json, math, os
from collections import defaultdict


def _norm_layer(lay):
    return lay.strip().lower()


def classify_layer(lay):
    l = _norm_layer(lay)
    if any(k in l for k in ("wall", "حائط", "حيط", "مباني", "طوب")):
        return "wall"
    if any(k in l for k in ("col", "عمود", "column")):
        return "column"
    if any(k in l for k in ("door", "باب", "أبواب", "ابواب")):
        return "door"
    if any(k in l for k in ("win", "شباك", "نافذ", "window", "glaz", "زجاج")):
        return "window"
    if any(k in l for k in ("grid", "محور", "اكس", "axis")):
        return "grid"
    if any(k in l for k in ("dim", "بعد", "dimension")):
        return "dim"
    if any(k in l for k in ("slab", "بلاطة", "سقف", "beam", "كمرة")):
        return "slab"
    if any(k in l for k in ("stair", "سلم", "strs", "step", "steps", "tread", "riser")):
        return "stair"
    if any(k in l for k in ("room", "غرف", "text", "نص")):
        return "text"
    return "other"


def _seg_len(s):
    return math.hypot(s["x2"] - s["x1"], s["y2"] - s["y1"])


def _angle(s):
    return math.degrees(math.atan2(abs(s["y2"] - s["y1"]), abs(s["x2"] - s["x1"])))


def compute_boq(data, cfg):
    lines = data["lines"]
    by = defaultdict(list)
    for s in lines:
        by[classify_layer(s["layer"])].append(s)

    wall_lines = [s for s in by["wall"] if _seg_len(s) > 0.05]
    # لو مفيش طبقة حوائط مصنفة: خذ كل الخطوط الطويلة المستقيمة كافتراضي
    if not wall_lines:
        wall_lines = [s for s in lines if _seg_len(s) > 0.3 and (_angle(s) < 2 or _angle(s) > 88)]

    wall_len = sum(_seg_len(s) for s in wall_lines)
    wall_h = float(cfg.get("wall_height", 3.0))
    door_area = float(cfg.get("door_area", 1.89))
    win_area = float(cfg.get("window_area", 1.8))

    n_doors = len(by["door"]) + sum(1 for i in data["inserts"] if "door" in i["name"].lower() or "باب" in i["name"])
    n_windows = len(by["window"]) + sum(1 for i in data["inserts"] if "win" in i["name"].lower() or "شباك" in i["name"])

    wall_gross = wall_len * wall_h
    openings = n_doors * door_area + n_windows * win_area
    wall_net = max(wall_gross - openings, 0.0)
    paint = wall_net * float(cfg.get("paint_sides", 2))

    # أعمدة: من البلوكات أو المستطيلات المغلقة على طبقة أعمدة
    col_inserts = [i for i in data["inserts"] if classify_layer(i["layer"]) == "column" or "col" in i["name"].lower()]
    cs = cfg.get("column_section", [0.3, 0.6])
    col_area = float(cs[0]) * float(cs[1])
    col_vol = len(col_inserts) * col_area * wall_h
    # مساحة الدور التقريبية: من امتداد خطوط الحوائط نفسها فقط — مش امتداد
    # اللوحة كلها، لأن اللوحات الحقيقية فيها تفاصيل بعيدة (سيكشنات، جداول،
    # مواقع) فامتداد اللوحة كله بيضخّم مساحة السقف بأضعاف مضاعفة.
    floor_area = 0.0
    if wall_lines:
        xs = [s["x1"] for s in wall_lines] + [s["x2"] for s in wall_lines]
        ys = [s["y1"] for s in wall_lines] + [s["y2"] for s in wall_lines]
        floor_area = max((max(xs) - min(xs)) * (max(ys) - min(ys)), 0.0)
    elif data.get("extents"):
        ext = data["extents"]
        floor_area = max((ext[2] - ext[0]) * (ext[3] - ext[1]), 0.0)
    slab_vol = floor_area * float(cfg.get("slab_thickness", 0.25))

    items = [
        ("حوائط مباني (م2 صافي)", round(wall_net, 2), "م2"),
        ("دهانات حوائط (م2)", round(paint, 2), "م2"),
        ("خرسانة أعمدة (م3)", round(col_vol, 2), "م3"),
        ("سقف خرسانة (م2)", round(floor_area, 2), "م2"),
        ("أبواب (عدد)", n_doors, "عدد"),
        ("نوافذ (م2)", round(n_windows * win_area, 2), "م2"),
    ]
    meta = {
        "wall_len": round(wall_len, 2), "wall_gross": round(wall_gross, 2),
        "openings": round(openings, 2), "n_doors": n_doors, "n_windows": n_windows,
        "n_columns": len(col_inserts), "floor_area": round(floor_area, 2),
        "n_wall_lines": len(wall_lines), "n_lines_total": len(lines),
        "n_texts": len(data["texts"]), "n_dims": len(data["dims"]),
    }
    return items, meta


def priced_rows(items, cfg):
    rates = cfg.get("rates", {})
    rows, total = [], 0.0
    for name, qty, unit in items:
        rate = float(rates.get(name, 0) or 0)
        val = qty * rate
        total += val
        rows.append((name, qty, unit, rate, round(val, 2)))
    return rows, round(total, 2)


def load_config(path):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return {}
