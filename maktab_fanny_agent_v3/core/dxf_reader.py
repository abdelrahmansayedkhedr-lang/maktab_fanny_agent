# -*- coding: utf-8 -*-
"""قارئ لوحات DXF: يستخرج الخطوط والأقواس والنصوص والأبعاد من كل طبقة."""
import ezdxf
from ezdxf.math import Vec3


def _seg(p1, p2):
    return (float(p1.x), float(p1.y), float(p2.x), float(p2.y))


def read_dxf(path):
    """يرجع dict فيه: lines, arcs, texts, dims, layers, blocks(إدخالات), extents"""
    doc = ezdxf.readfile(path)
    msp = doc.modelspace()
    # تحويل الوحدات إلى المتر: INSUNITS في DXF (1=بوصة، 2=قدم، 4=مليمتر،
    # 5=سنتيمتر، 6=متر). لوحات حقيقية كتير مرسومة بالمليمتر؛ من غير التحويل
    # ده الحصر بيطلع أرقام ×1000 غلط. لو الـ header مش محدد (0) بنسيبها متر.
    try:
        insunits = int(doc.header.get("$INSUNITS", 0) or 0)
    except Exception:
        insunits = 0
    unit_to_m = {1: 0.0254, 2: 0.3048, 4: 0.001, 5: 0.01, 6: 1.0}.get(insunits, 1.0)
    def U(v):
        return float(v) * unit_to_m
    lines, arcs, texts, dims, inserts = [], [], [], [], []
    layers = set()
    xs, ys = [], []

    def note(x, y):
        xs.append(x); ys.append(y)

    for e in msp:
        t = e.dxftype()
        lay = e.dxf.get("layer", "0")
        layers.add(lay)
        try:
            if t == "LINE":
                s, en = e.dxf.start, e.dxf.end
                lines.append({"layer": lay, "x1": U(s.x), "y1": U(s.y), "x2": U(en.x), "y2": U(en.y)})
                note(U(s.x), U(s.y)); note(U(en.x), U(en.y))
            elif t == "LWPOLYLINE":
                pts = [(U(p[0]), U(p[1])) for p in e.get_points()]
                closed = bool(e.closed)
                seq = pts + ([pts[0]] if closed and len(pts) > 1 else [])
                for a, b in zip(seq, seq[1:]):
                    lines.append({"layer": lay, "x1": a[0], "y1": a[1], "x2": b[0], "y2": b[1]})
                    note(a[0], a[1])
                if pts:
                    note(pts[-1][0], pts[-1][1])
            elif t == "POLYLINE":
                pts = [(U(v.dxf.location.x), U(v.dxf.location.y)) for v in e.vertices]
                seq = pts + ([pts[0]] if e.is_closed and len(pts) > 1 else [])
                for a, b in zip(seq, seq[1:]):
                    lines.append({"layer": lay, "x1": a[0], "y1": a[1], "x2": b[0], "y2": b[1]})
                    note(a[0], a[1])
            elif t in ("ARC", "CIRCLE"):
                c = e.dxf.center
                arcs.append({"layer": lay, "cx": U(c.x), "cy": U(c.y), "r": U(e.dxf.radius),
                             "a0": e.dxf.get("start_angle", 0), "a1": e.dxf.get("end_angle", 360)})
                note(U(c.x - e.dxf.radius), U(c.y)); note(U(c.x + e.dxf.radius), U(c.y))
            elif t == "TEXT":
                p = e.dxf.insert
                texts.append({"layer": lay, "x": U(p.x), "y": U(p.y), "text": e.dxf.text})
                note(U(p.x), U(p.y))
            elif t == "MTEXT":
                p = e.dxf.insert
                texts.append({"layer": lay, "x": U(p.x), "y": U(p.y), "text": e.text})
                note(U(p.x), U(p.y))
            elif t == "INSERT":
                p = e.dxf.insert
                inserts.append({"layer": lay, "name": e.dxf.name, "x": U(p.x), "y": U(p.y),
                                "sx": e.dxf.get("xscale", 1.0), "sy": e.dxf.get("yscale", 1.0),
                                "rot": e.dxf.get("rotation", 0.0)})
                note(U(p.x), U(p.y))
            elif t == "DIMENSION":
                try:
                    txt = e.dxf.get("text", "")
                    meas = e.measurement if hasattr(e, "measurement") else None
                    if meas is not None:
                        meas = float(meas) * unit_to_m
                except Exception:
                    txt, meas = "", None
                if txt:
                    dims.append({"layer": lay, "text": txt, "measurement": meas})
        except Exception:
            continue

    ext = None
    if xs:
        ext = (min(xs), min(ys), max(xs), max(ys))
    return {"lines": lines, "arcs": arcs, "texts": texts, "dims": dims,
            "layers": sorted(layers), "inserts": inserts, "extents": ext, "path": path,
            "insunits": insunits, "unit_to_m": unit_to_m}


def snap(p, tol=0.02):
    return (round(p[0] / tol) * tol, round(p[1] / tol) * tol)


def polyline_length(pts):
    return sum(((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5 for a, b in zip(pts, pts[1:]))
