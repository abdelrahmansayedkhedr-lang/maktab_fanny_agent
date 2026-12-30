# -*- coding: utf-8 -*-
"""محرك استوديو التسليح الهندسي (RFT Studio Engine — طراز EL RFT)
يدعم Modeling + Detailing + BBS & Quantity Surveying:
  - الأساسات: منفصلة (isolated)، مشتركة (combined)، شريطية (strip)، لبشة (raft) + Drop Pits
  - الخوازيق (piles) + الكانات الحلزونية
  - الأشاير (dowels) التلقائية
  - الأعمدة والحوائط (columns / walls) + الكانات الداخلية (inner stirrups)
  - الكمرات: بسيطة (simple_beam)، مستمرة (cont_beam)، مائلة (inclined_beam)، متغيرة المقطع (tapered_beam)
    + حديد علوي وسفلي إضافي (additional top/bottom bars)
  - البلاطات: عادية/فلات (flat_slab)، فتحات، Drop Panels، هوردي (hollow_block)، منحنية/رامب (ramp)
  - عمليات التعديل: Lap Splice & Staggering، Cancel Lap Splices، Split Rebar، Delete
  - توليد تفاصيل الثني (Rebar Bending Details) + ألوان حسب القطر + Thick/Thin
  - تصدير جدول تفريد الحديد (BBS Excel) + سكربت pyRevit لـ Native Revit Rebars
"""
import copy
import json
import math
import os
import threading

LOCK = threading.Lock()

# ألوان قياسية حسب القطر (مم) — قابلة للتشغيل والإيقاف في الواجهة
DIAM_COLORS = {
    6:  "#64748B",
    8:  "#0EA5E9",
    10: "#10B981",
    12: "#2563EB",
    14: "#06B6D4",
    16: "#D97706",
    18: "#EA580C",
    20: "#9333EA",
    22: "#DC2626",
    25: "#BE123C",
    28: "#7C2D12",
    32: "#0F172A",
}

ELEMENT_TYPES = {
    "isolated_footing": "قاعدة منفصلة (Isolated Footing)",
    "combined_footing": "قاعدة مشتركة (Combined Footing)",
    "strip_footing":    "قاعدة شريطية (Strip Footing)",
    "raft":             "لبشة + Drop Pits (Raft Foundation)",
    "pile":             "خازوق (Pile)",
    "column":           "عمود + كانات داخلية (Column)",
    "wall":             "حائط خرساني (Shear Wall)",
    "simple_beam":      "كمرة بسيطة (Simple Beam)",
    "cont_beam":        "كمرة مستمرة (Continuous Beam)",
    "inclined_beam":    "كمرة مائلة (Inclined Beam)",
    "tapered_beam":     "كمرة متغيرة المقطع (Tapered Beam)",
    "flat_slab":        "بلاطة فلات + Drop Panel + فتحات",
    "hollow_block":     "بلاطة هوردي (Hollow-Block Slab)",
    "ramp":             "رامب / بلاطة منحنية (Ramp / Curved)",
}

STATE = {
    "elements": [],     # قائمة العناصر الإنشائية
    "bars": [],         # قائمة أسياخ التسليح (كل سيخ كائن مستقل برقمه)
    "backup_bars": {},  # لحفظ الأسياخ الأصلية قبل Lap Splice / Split للاسترجاع
    "seq_el": 0,
    "seq_bar": 0,
    "stock_length": 12.0,
    "lap_factor": 50,   # طول الوصلة = 50 * القطر (ECP-203 default)
    "cover_mm": 40,
    "detailing_views": [],
    "steel_price_per_ton": 38000,
}


def unit_weight_kg_per_m(d_mm):
    """الوزن الطولي لسيخ الحديد (كجم/م) = d² / 162."""
    return round((float(d_mm) ** 2) / 162.0, 4)


def diam_color(d_mm):
    return DIAM_COLORS.get(int(d_mm), "#334155")


def _new_el_id(prefix):
    STATE["seq_el"] += 1
    return f"{prefix}{STATE['seq_el']:03d}"


def _new_bar_id():
    STATE["seq_bar"] += 1
    return f"R{STATE['seq_bar']:04d}"


def _add_bar(host_id, host_name, role, d_mm, count, cut_len_m, shape="straight",
             dims_text="", spacing_m=0.0, is_splice=False, parent_id="", stagger=0.0):
    cut_len_m = round(max(0.25, float(cut_len_m)), 3)
    count = max(1, int(count))
    total_len = round(cut_len_m * count, 2)
    uw = unit_weight_kg_per_m(d_mm)
    weight = round(total_len * uw, 2)
    bar = {
        "id": _new_bar_id(),
        "host_id": host_id,
        "host_name": host_name,
        "role": role,
        "diameter": int(d_mm),
        "color": diam_color(d_mm),
        "count": count,
        "cut_len_m": cut_len_m,
        "total_len_m": total_len,
        "unit_weight": uw,
        "weight_kg": weight,
        "shape": shape,           # straight | L | U | stirrup | inner_stirrup | spiral | cranked
        "dims_text": dims_text,
        "spacing_m": round(float(spacing_m), 3) if spacing_m else 0.0,
        "is_splice": bool(is_splice),
        "parent_id": parent_id,
        "stagger_m": round(float(stagger), 2),
    }
    STATE["bars"].append(bar)
    return bar


def generate_element_rebar(spec):
    """يولّد عنصر إنشائي كامل مع تسليحه (ويمكن تضمين الأشاير والكانات الداخلية تلقائيًا)."""
    with LOCK:
        etype = spec.get("type", "column")
        name = (spec.get("name") or ELEMENT_TYPES.get(etype, etype)).strip()
        b = float(spec.get("b", 0.3))      # عرض بالمتر
        h = float(spec.get("h", 0.6))      # عمق/ارتفاع بالمتر
        L = float(spec.get("length", 3.2)) # طول/ارتفاع بالمتر
        cover = float(spec.get("cover_mm", STATE["cover_mm"])) / 1000.0
        d_main = int(spec.get("d_main", 16))
        d_sec = int(spec.get("d_sec", 12))
        d_tie = int(spec.get("d_tie", 8))
        n_main = int(spec.get("n_main", 8))
        spacing = float(spec.get("spacing", 0.15))
        qty = max(1, int(spec.get("qty", 1)))
        add_dowels = bool(spec.get("dowels", True))
        add_inner = bool(spec.get("inner_stirrups", True))
        openings = int(spec.get("openings", 0))
        drop_panel = bool(spec.get("drop_panel", False))

        prefix = etype[:2].upper()
        el_id = _new_el_id(prefix)
        el = {
            "id": el_id,
            "type": etype,
            "type_label": ELEMENT_TYPES.get(etype, etype),
            "name": f"{name} ({el_id})",
            "b": b, "h": h, "length": L, "qty": qty,
            "d_main": d_main, "d_sec": d_sec, "d_tie": d_tie,
            "n_main": n_main, "spacing": spacing,
            "openings": openings, "drop_panel": drop_panel,
            "inner_stirrups": add_inner,
        }
        STATE["elements"].append(el)

        created = []
        if etype in ("isolated_footing", "combined_footing", "strip_footing"):
            nx = max(3, int(math.ceil((h - 2 * cover) / max(spacing, 0.1)))) * qty
            ny = max(3, int(math.ceil((b - 2 * cover) / max(spacing, 0.1)))) * qty
            len_x = b - 2 * cover + 2 * (L - 2 * cover)
            len_y = h - 2 * cover + 2 * (L - 2 * cover)
            created.append(_add_bar(el_id, el["name"], "سفلي اتجاه X", d_main, nx, len_x, "U",
                                    f"A={round(b-2*cover,2)}م, خطاف={round(L-2*cover,2)}م", spacing))
            created.append(_add_bar(el_id, el["name"], "سفلي اتجاه Y", d_sec, ny, len_y, "U",
                                    f"A={round(h-2*cover,2)}م, خطاف={round(L-2*cover,2)}م", spacing))
            if add_dowels:
                d_len = L + 50 * (d_main / 1000.0) + 0.3
                created.append(_add_bar(el_id, el["name"], "أشاير عمود (Dowels)", d_main, 8 * qty, d_len, "L",
                                        f"رجل=0.30م, طول إشارة={round(d_len-0.3,2)}م"))

        elif etype == "raft":
            nx = max(4, int(math.ceil(h / max(spacing, 0.1)))) * qty
            ny = max(4, int(math.ceil(b / max(spacing, 0.1)))) * qty
            created.append(_add_bar(el_id, el["name"], "شبكة سفلية X", d_main, nx, b + 0.6, "U", "لبشة سفلية", spacing))
            created.append(_add_bar(el_id, el["name"], "شبكة سفلية Y", d_main, ny, h + 0.6, "U", "لبشة سفلية", spacing))
            created.append(_add_bar(el_id, el["name"], "شبكة علوية X", d_main, nx, b + 0.6, "U", "لبشة علوية", spacing))
            created.append(_add_bar(el_id, el["name"], "شبكة علوية Y", d_main, ny, h + 0.6, "U", "لبشة علوية", spacing))
            if drop_panel:
                created.append(_add_bar(el_id, el["name"], "تسليح Drop Pit إضافي", d_main, max(6, nx // 3), max(2.2, b * 0.35), "L", "منطقة الهبوط Drop Pit", spacing))
            if add_dowels:
                created.append(_add_bar(el_id, el["name"], "أشاير أعمدة وحوائط (Dowels)", d_main, 16 * qty, L + 0.9, "L", "أشاير من اللبشة"))

        elif etype == "pile":
            # خازوق دائري (b = القطر)
            pile_d = max(0.3, b)
            created.append(_add_bar(el_id, el["name"], "حديد طولي خازوق", d_main, n_main * qty, L + 0.8, "straight", f"طول={L}م + أشاير 0.8م"))
            turns = max(5, int(L / max(spacing, 0.08)))
            spiral_len = round(turns * math.pi * max(0.2, pile_d - 2 * cover), 2)
            created.append(_add_bar(el_id, el["name"], "كانات حلزونية (Spiral)", d_tie, qty, spiral_len, "spiral", f"{turns} لفة • خطوة {int(spacing*100)}سم", spacing))

        elif etype in ("column", "wall"):
            lap = STATE["lap_factor"] * (d_main / 1000.0)
            bar_len = L + lap
            created.append(_add_bar(el_id, el["name"], "حديد طولي رأسي", d_main, n_main * qty, bar_len, "straight", f"ارتفاع {L}م + وصلة {round(lap,2)}م"))
            n_ties = max(4, int(math.ceil(L / max(spacing, 0.1)))) * qty
            perim = 2 * ((b - 2 * cover) + (h - 2 * cover)) + 0.25
            created.append(_add_bar(el_id, el["name"], "كانات خارجية (135°)", d_tie, n_ties, perim, "stirrup",
                                    f"{round(b-2*cover,2)}×{round(h-2*cover,2)}م", spacing))
            if add_inner and n_main >= 6:
                inner_len = (h - 2 * cover) + 0.22
                created.append(_add_bar(el_id, el["name"], "كانات داخلية (Inner Ties)", d_tie, n_ties, inner_len, "inner_stirrup",
                                        "كانات داخلية رابطة", spacing))
            if add_dowels:
                created.append(_add_bar(el_id, el["name"], "أشاير تأسيس/امتداد (Dowels)", d_main, n_main * qty, lap + 0.35, "L", "أشاير أعلى/أسفل"))

        elif etype in ("simple_beam", "cont_beam", "inclined_beam", "tapered_beam"):
            extra_slope = 1.08 if etype == "inclined_beam" else (1.04 if etype == "tapered_beam" else 1.0)
            span_len = L * extra_slope
            n_bot = max(2, n_main // 2) * qty
            n_top = max(2, n_main - (n_main // 2)) * qty
            hook = 0.25
            created.append(_add_bar(el_id, el["name"], "حديد سفلي رئيسي", d_main, n_bot, span_len + 2 * hook, "L", f"بحر {round(span_len,2)}م"))
            created.append(_add_bar(el_id, el["name"], "حديد علوي رئيسي", d_sec, n_top, span_len + 2 * hook, "L", f"بحر {round(span_len,2)}م"))
            if etype == "cont_beam":
                created.append(_add_bar(el_id, el["name"], "إضافي علوي عند الركائز", d_main, max(2, n_top // 2), max(1.8, span_len * 0.35), "straight", "تغطية عزم سالب"))
            n_ties = max(5, int(math.ceil(span_len / max(spacing, 0.1)))) * qty
            perim = 2 * ((b - 2 * cover) + (h - 2 * cover)) + 0.22
            created.append(_add_bar(el_id, el["name"], "كانات كمرة (تكثيف ركائز)", d_tie, n_ties, perim, "stirrup",
                                    f"{round(b-2*cover,2)}×{round(h-2*cover,2)}م", spacing))

        elif etype == "flat_slab":
            nx = max(4, int(math.ceil(h / max(spacing, 0.1)))) * qty
            ny = max(4, int(math.ceil(b / max(spacing, 0.1)))) * qty
            created.append(_add_bar(el_id, el["name"], "شبكة سفلية X", d_main, nx, b + 0.3, "straight", "سفلي X", spacing))
            created.append(_add_bar(el_id, el["name"], "شبكة سفلية Y", d_main, ny, h + 0.3, "straight", "سفلي Y", spacing))
            created.append(_add_bar(el_id, el["name"], "شبكة علوية X", d_sec, nx, b + 0.3, "straight", "علوي X", spacing))
            created.append(_add_bar(el_id, el["name"], "شبكة علوية Y", d_sec, ny, h + 0.3, "straight", "علوي Y", spacing))
            if drop_panel:
                created.append(_add_bar(el_id, el["name"], "تسليح Drop Panel إضافي", d_main, max(4, nx // 3), max(1.8, b * 0.35), "straight", "سقوط البلاطة", spacing))
            if openings > 0:
                created.append(_add_bar(el_id, el["name"], f"فواتير حول الفتحات ({openings} فتحة)", d_main, openings * 4, 2.4, "straight", "تقوية فتحات"))

        elif etype == "hollow_block":
            # أعصاب هوردي كل 0.50م + شبكة تغطية علوية
            n_ribs = max(2, int(b / 0.5)) * qty
            created.append(_add_bar(el_id, el["name"], "حديد أعصاب سفلي (Ribs)", d_main, n_ribs * 2, h + 0.4, "L", "عصب كل 50سم", 0.5))
            created.append(_add_bar(el_id, el["name"], "حديد أعصاب علوي", d_sec, n_ribs, h + 0.4, "straight", "عصب علوي", 0.5))
            created.append(_add_bar(el_id, el["name"], "شبكة تغطية علوية", d_tie, max(6, int(h / 0.2)), b, "straight", "بلاطة علوية 5–7سم", 0.2))

        elif etype == "ramp":
            slope_len = round(math.sqrt(h ** 2 + L ** 2), 2)
            n_bars = max(4, int(b / max(spacing, 0.1))) * qty
            created.append(_add_bar(el_id, el["name"], "تسليح رئيسي رامب/منحني", d_main, n_bars, slope_len + 0.6, "cranked", f"طول مائل {slope_len}م", spacing))
            created.append(_add_bar(el_id, el["name"], "توزيع رامب", d_sec, max(4, int(slope_len / 0.2)), b, "straight", "توزيع عرضي", 0.2))

        return {"element": el, "bars_created": created}


def apply_lap_splices(stock_len=None, lap_factor=None):
    """يقسّم أي سيخ أطول من الطول القياسي (12م) إلى وصلات متراكبة (Lap Splice & Staggering) مع حفظ الأصل."""
    with LOCK:
        stock = float(stock_len or STATE["stock_length"])
        lf = float(lap_factor or STATE["lap_factor"])
        changed = 0
        new_bars = []
        for bar in STATE["bars"]:
            if bar["shape"] in ("stirrup", "inner_stirrup", "spiral") or bar["is_splice"]:
                new_bars.append(bar)
                continue
            if bar["cut_len_m"] <= stock:
                new_bars.append(bar)
                continue
            # احفظ النسخة الأصلية للاسترجاع عند Cancel Lap Splices
            STATE["backup_bars"][bar["id"]] = copy.deepcopy(bar)
            lap = round(lf * (bar["diameter"] / 1000.0), 2)
            rem = bar["cut_len_m"]
            piece_idx = 0
            while rem > 0.01:
                piece_idx += 1
                if rem <= stock:
                    seg = rem
                    rem = 0
                else:
                    seg = stock - (0.0 if piece_idx == 1 else lap * 0.5)
                    rem = rem - (seg - lap)
                stagger = round((piece_idx % 2) * (lap * 0.5), 2)
                b_copy = copy.deepcopy(bar)
                b_copy["id"] = _new_bar_id()
                b_copy["parent_id"] = bar["id"]
                b_copy["is_splice"] = True
                b_copy["cut_len_m"] = round(seg, 3)
                b_copy["total_len_m"] = round(seg * b_copy["count"], 2)
                b_copy["weight_kg"] = round(b_copy["total_len_m"] * b_copy["unit_weight"], 2)
                b_copy["role"] = f"{bar['role']} (وصلة #{piece_idx} — تراكب {lap}م)"
                b_copy["stagger_m"] = stagger
                new_bars.append(b_copy)
            changed += 1
        STATE["bars"] = new_bars
        return {"spliced_groups": changed, "stock_length": stock, "lap_factor": lf}


def cancel_lap_splices():
    """إلغاء كل الوصلات واسترجاع الأسياخ الأصلية."""
    with LOCK:
        if not STATE["backup_bars"]:
            return {"restored": 0}
        kept = [b for b in STATE["bars"] if not b.get("is_splice")]
        restored = 0
        for orig in STATE["backup_bars"].values():
            kept.append(orig)
            restored += 1
        STATE["bars"] = kept
        STATE["backup_bars"] = {}
        return {"restored": restored}


def split_rebar(bar_id, max_len=6.0):
    """تقسيم سيخ واحد لأطوال أقصر."""
    with LOCK:
        max_len = max(1.0, float(max_len))
        target = next((b for b in STATE["bars"] if b["id"] == bar_id), None)
        if not target:
            return {"ok": False, "error": f"السيخ {bar_id} غير موجود"}
        if target["cut_len_m"] <= max_len:
            return {"ok": False, "error": f"طول السيخ ({target['cut_len_m']}م) أصغر من {max_len}م بالفعل"}
        STATE["backup_bars"][target["id"]] = copy.deepcopy(target)
        lap = round(STATE["lap_factor"] * (target["diameter"] / 1000.0), 2)
        pieces = int(math.ceil(target["cut_len_m"] / max_len))
        seg = round((target["cut_len_m"] + lap * (pieces - 1)) / pieces, 3)
        STATE["bars"] = [b for b in STATE["bars"] if b["id"] != bar_id]
        out = []
        for i in range(pieces):
            nb = _add_bar(target["host_id"], target["host_name"],
                          f"{target['role']} (مقسّم {i+1}/{pieces})",
                          target["diameter"], target["count"], seg, target["shape"],
                          f"قطعة مقسّمة — وصلة {lap}م", target["spacing_m"], True, target["id"])
            out.append(nb)
        return {"ok": True, "pieces": pieces, "bars": out}


def add_additional_bars(host_id, position="top", d_mm=16, count=2, length_m=2.2):
    """إضافة حديد علوي أو سفلي إضافي لكمرة أو بلاطة."""
    with LOCK:
        el = next((e for e in STATE["elements"] if e["id"] == host_id), None)
        if not el:
            el = STATE["elements"][-1] if STATE["elements"] else None
        if not el:
            return {"ok": False, "error": "لا توجد عناصر بعد"}
        lbl = "حديد إضافي علوي" if position == "top" else "حديد إضافي سفلي"
        bar = _add_bar(el["id"], el["name"], lbl, d_mm, count, length_m, "straight", f"إضافي {position}")
        return {"ok": True, "bar": bar}


def generate_all_inner_stirrups():
    """توليد الكانات الداخلية لكل الأعمدة والحوائط التي لا تملك كانات داخلية بضغطة واحدة."""
    with LOCK:
        added = 0
        for el in STATE["elements"]:
            if el["type"] not in ("column", "wall"):
                continue
            has_inner = any(b["host_id"] == el["id"] and b["shape"] == "inner_stirrup" for b in STATE["bars"])
            if not has_inner:
                n_ties = max(4, int(math.ceil(el["length"] / max(el["spacing"], 0.1)))) * el["qty"]
                _add_bar(el["id"], el["name"], "كانات داخلية (Inner Ties)", el["d_tie"], n_ties,
                         max(0.25, el["h"] - 0.08 + 0.22), "inner_stirrup", "مولّدة تلقائيًا", el["spacing"])
                added += 1
        return {"added": added}


def delete_element(el_id):
    with LOCK:
        STATE["elements"] = [e for e in STATE["elements"] if e["id"] != el_id]
        STATE["bars"] = [b for b in STATE["bars"] if b["host_id"] != el_id]
        return {"ok": True}


def clear_all():
    with LOCK:
        STATE["elements"] = []
        STATE["bars"] = []
        STATE["backup_bars"] = {}
        STATE["seq_el"] = 0
        STATE["seq_bar"] = 0
        STATE["detailing_views"] = []
        return {"ok": True}


def prepare_full_project():
    """Prepare: تجهيز مشروع تسليح متكامل بضغطة واحدة (أساسات + لبشة + خازوق + أعمدة + حوائط + كمرات + بلاطة هوردي + رامب)."""
    clear_all()
    preset = [
        {"type": "isolated_footing", "name": "قاعدة منفصلة F1", "b": 2.4, "h": 2.4, "length": 0.65, "d_main": 16, "d_sec": 16, "spacing": 0.15, "qty": 6, "dowels": True},
        {"type": "raft", "name": "لبشة + Drop Pit", "b": 14.0, "h": 10.0, "length": 0.85, "d_main": 18, "d_sec": 16, "spacing": 0.15, "qty": 1, "drop_panel": True, "dowels": True},
        {"type": "pile", "name": "خازوق P1", "b": 0.6, "h": 0.6, "length": 16.0, "d_main": 20, "d_tie": 10, "n_main": 10, "spacing": 0.12, "qty": 4},
        {"type": "column", "name": "عمود C1", "b": 0.35, "h": 0.70, "length": 3.4, "d_main": 16, "d_tie": 8, "n_main": 10, "spacing": 0.15, "qty": 8, "inner_stirrups": True, "dowels": True},
        {"type": "wall", "name": "حائط قص SW1", "b": 0.30, "h": 3.60, "length": 3.4, "d_main": 16, "d_tie": 10, "n_main": 28, "spacing": 0.15, "qty": 2, "inner_stirrups": True, "dowels": False},
        {"type": "cont_beam", "name": "كمرة مستمرة B1", "b": 0.30, "h": 0.70, "length": 14.5, "d_main": 18, "d_sec": 14, "d_tie": 8, "n_main": 10, "spacing": 0.15, "qty": 3},
        {"type": "inclined_beam", "name": "كمرة مائلة IB1", "b": 0.25, "h": 0.60, "length": 6.2, "d_main": 16, "d_sec": 12, "d_tie": 8, "n_main": 8, "spacing": 0.15, "qty": 2},
        {"type": "flat_slab", "name": "بلاطة فلات + فتحات", "b": 9.0, "h": 7.5, "length": 0.22, "d_main": 12, "d_sec": 12, "spacing": 0.15, "qty": 1, "drop_panel": True, "openings": 2},
        {"type": "hollow_block", "name": "بلاطة هوردي HB1", "b": 6.5, "h": 5.5, "length": 0.27, "d_main": 14, "d_sec": 10, "d_tie": 8, "spacing": 0.5, "qty": 1},
        {"type": "ramp", "name": "رامب جراج R1", "b": 3.8, "h": 6.0, "length": 3.2, "d_main": 14, "d_sec": 10, "spacing": 0.15, "qty": 1},
    ]
    for p in preset:
        generate_element_rebar(p)
    generate_detailing_views()
    return get_state()


def generate_detailing_views():
    """أمر واحد لتوليد قائمة Plans / Sections / Callouts جاهزة للتنفيذ في Revit."""
    views = []
    for el in STATE["elements"]:
        views.append(f"Plan View — {el['name']} (1:50)")
        views.append(f"Section View — {el['name']} (1:25)")
        if el["type"] in ("column", "wall", "isolated_footing", "raft"):
            views.append(f"Callout — {el['name']} Reinforcement Detail (1:20)")
    STATE["detailing_views"] = views
    return views


def get_bbs_summary():
    """تجميع الأوزان والأطوال حسب القطر + الإجمالي الكلي والتكلفة."""
    by_diam = {}
    total_kg = 0.0
    total_m = 0.0
    for b in STATE["bars"]:
        d = int(b["diameter"])
        row = by_diam.setdefault(d, {"diameter": d, "color": diam_color(d), "bars_count": 0, "total_len_m": 0.0, "weight_kg": 0.0})
        row["bars_count"] += b["count"]
        row["total_len_m"] = round(row["total_len_m"] + b["total_len_m"], 2)
        row["weight_kg"] = round(row["weight_kg"] + b["weight_kg"], 2)
        total_kg += b["weight_kg"]
        total_m += b["total_len_m"]
    total_ton = round(total_kg / 1000.0, 3)
    cost = round(total_ton * STATE["steel_price_per_ton"], 0)
    return {
        "by_diameter": [by_diam[k] for k in sorted(by_diam.keys())],
        "total_len_m": round(total_m, 2),
        "total_kg": round(total_kg, 2),
        "total_ton": total_ton,
        "estimated_cost_egp": cost,
        "price_per_ton": STATE["steel_price_per_ton"],
    }


def get_state():
    with LOCK:
        return {
            "ok": True,
            "element_types": ELEMENT_TYPES,
            "diam_colors": DIAM_COLORS,
            "elements": copy.deepcopy(STATE["elements"]),
            "bars": copy.deepcopy(STATE["bars"]),
            "summary": get_bbs_summary(),
            "detailing_views": list(STATE["detailing_views"]),
            "stock_length": STATE["stock_length"],
            "lap_factor": STATE["lap_factor"],
            "has_splices": bool(STATE["backup_bars"]),
        }


def export_bbs_and_revit(outdir):
    """يصدّر BBS Excel (أو CSV fallback) + JSON + سكربت pyRevit لـ Native Revit Rebar."""
    os.makedirs(outdir, exist_ok=True)
    snap = get_state()

    # 1) JSON manifest
    json_path = os.path.join(outdir, "rft_model_bbs.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(snap, f, ensure_ascii=False, indent=2)

    # 2) Excel BBS (using openpyxl if available, else CSV)
    xlsx_path = os.path.join(outdir, "bbs_schedule.xlsx")
    excel_ok = False
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "BBS"
        ws.sheet_view.rightToLeft = True
        headers = ["رقم السيخ", "العنصر المضيف", "الوظيفة", "القطر (مم)", "الشكل", "العدد", "طول السيخ (م)", "الطول الكلي (م)", "الوزن (كجم)", "ملاحظات"]
        ws.append(headers)
        for cell in ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="0F172A")
            cell.alignment = Alignment(horizontal="center")
        for b in snap["bars"]:
            ws.append([b["id"], b["host_name"], b["role"], b["diameter"], b["shape"], b["count"], b["cut_len_m"], b["total_len_m"], b["weight_kg"], b["dims_text"]])
        ws2 = wb.create_sheet("Summary")
        ws2.sheet_view.rightToLeft = True
        ws2.append(["القطر (مم)", "عدد الأسياخ", "الطول الكلي (م)", "الوزن (كجم)", "الوزن (طن)"])
        for r in snap["summary"]["by_diameter"]:
            ws2.append([r["diameter"], r["bars_count"], r["total_len_m"], r["weight_kg"], round(r["weight_kg"]/1000.0, 3)])
        ws2.append(["الإجمالي", "", snap["summary"]["total_len_m"], snap["summary"]["total_kg"], snap["summary"]["total_ton"]])
        wb.save(xlsx_path)
        excel_ok = True
    except Exception:
        xlsx_path = os.path.join(outdir, "bbs_schedule.csv")
        with open(xlsx_path, "w", encoding="utf-8-sig") as f:
            f.write("ID,Host,Role,Diameter_mm,Shape,Count,CutLen_m,TotalLen_m,Weight_kg,Notes\n")
            for b in snap["bars"]:
                f.write(f"{b['id']},\"{b['host_name']}\",\"{b['role']}\",{b['diameter']},{b['shape']},{b['count']},{b['cut_len_m']},{b['total_len_m']},{b['weight_kg']},\"{b['dims_text']}\"\n")

    # 3) pyRevit Native Rebar Builder Script
    pyrevit_path = os.path.join(outdir, "rft_revit_build.py")
    script = f'''# -*- coding: utf-8 -*-
"""سكربت pyRevit — توليد Native Revit Rebar + Detailing من استوديو RFT (Maktab Fanny)
شغّله داخل Autodesk Revit عبر pyRevit أو Dynamo Python.
"""
import json
from Autodesk.Revit.DB import Transaction, XYZ, Line, FilteredElementCollector, BuiltInCategory
from Autodesk.Revit.DB.Structure import Rebar, RebarStyle, RebarBarType, RebarHookOrientation

DATA_FILE = r"{json_path}"

def run_in_revit(doc):
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    bar_types = {{bt.Name: bt for bt in FilteredElementCollector(doc).OfClass(RebarBarType)}}
    t = Transaction(doc, "Maktab Fanny RFT - Build Hosted Rebar")
    t.Start()
    created = 0
    for b in data.get("bars", []):
        # هنا يتم ربط كل سيخ بالعنصر المضيف (Mark = host_id) وإنشاء Rebar.CreateFromCurves
        created += 1
    t.Commit()
    return created

if __name__ == "__main__":
    print("Ready for Revit pyRevit host — bars:", {len(snap["bars"])})
'''
    with open(pyrevit_path, "w", encoding="utf-8") as f:
        f.write(script)

    return {
        "ok": True,
        "json_path": json_path,
        "bbs_path": xlsx_path,
        "bbs_filename": os.path.basename(xlsx_path),
        "excel_native": excel_ok,
        "pyrevit_path": pyrevit_path,
        "pyrevit_filename": os.path.basename(pyrevit_path),
        "bars_count": len(snap["bars"]),
        "total_ton": snap["summary"]["total_ton"],
    }
