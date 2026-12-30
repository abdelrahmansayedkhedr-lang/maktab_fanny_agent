# -*- coding: utf-8 -*-
"""حصر متخصص للوحات السلالم: عدد الدرجات، خطوط المشي، درابزين/هاندريل،
ومساحات تقديرية — تُستخرج فقط من عناصر مرسومة فعلًا في اللوحة (من غير تخمين)."""
import math
from collections import defaultdict
from core.boq import classify_layer


def _seg_len(s):
    return math.hypot(s["x2"] - s["x1"], s["y2"] - s["y1"])


def _is_stair_layer(lay):
    l = lay.strip().lower()
    # "strs" يغطي طبقات AIA الشائعة مثل S-STRS-ANNO و A-STRS-*، و "a-step"
    # طبقة الدرجات في لوحات معمارية كتير (مثل لوحة السلم الحقيقية المختبرة).
    return any(k in l for k in ("stair", "سلم", "سلالم", "tread", "riser", "درج", "درجة",
                                  "strs", "step", "steps"))


def _is_rail_layer(lay):
    l = lay.strip().lower()
    return any(k in l for k in ("rail", "درابزين", "handrail", "هاندريل", "balustrade", "guard",
                                  "baluster", "newel"))


def compute_stair_boq(data):
    lines = data["lines"]
    stair_lines = [s for s in lines if _is_stair_layer(s["layer"]) or classify_layer(s["layer"]) == "stair"]
    rail_lines = [s for s in lines if _is_rail_layer(s["layer"])]

    # درجات: خطوط أفقية قصيرة متكررة على طبقات السلم (خطوط الدرج في المساقط)
    tread_candidates = [s for s in stair_lines
                        if _seg_len(s) > 0.05 and (abs(s["y2"] - s["y1"]) < 0.01 or abs(s["x2"] - s["x1"]) < 0.01)]
    # تجميع بالطول لتقدير عدد الدرجات المميزة
    lengths = defaultdict(int)
    for s in tread_candidates:
        lengths[round(_seg_len(s), 2)] += 1
    n_treads = len(tread_candidates)

    rail_len = sum(_seg_len(s) for s in rail_lines)
    rail_count = len(rail_lines)

    # خطوط مشي/اتجاه (أسهم) على طبقات سلم: أطوالها مؤشر على مسار الحركة
    arrows = [s for s in stair_lines if _seg_len(s) > 1.0]

    items = [
        ("درجات سلم مرسومة (خطوط درج في اللوحة)", n_treads, "درجة"),
        ("خطوط درابزين/هاندريل مرسومة", rail_count, "خط"),
        ("إجمالي طول الدرابزين/الهاندريل (م)", round(rail_len, 2), "م"),
        ("خطوط مسار/اتجاه سلم طويلة", len(arrows), "خط"),
    ]
    meta = {
        "stair_lines_total": len(stair_lines),
        "rail_lines_total": rail_count,
        "tread_lengths_histogram": dict(sorted(lengths.items())[:10]),
    }
    return items, meta
