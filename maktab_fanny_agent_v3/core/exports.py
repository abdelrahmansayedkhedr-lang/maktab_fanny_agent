# -*- coding: utf-8 -*-
"""تصديرات كائنات حقيقية من المانيفست الموحّد (نفس الأرقام والأسماء في كل صيغة):
- DXF: بلوكات MF_ELEM (خط/نقطة + ATTRIB: ID, NAME, TYPE, LEVEL, MATERIAL, HOST, DIAMETER للسيخ)
  + XDATA برقم العنصر، وLWPOLYLINE مغلقة للحوائط/البلاطات على طبقات مسماة. مش خطوط عمياء.
- سيكشن DXF: قطاع جانبي موسوم برقم كل عنصر.
- IFC4: IfcWall/IfcColumn/IfcSlab/IfcStair/IfcDoor/IfcWindow/IfcReinforcingBar
  بـ Tag=رقم العنصر وName=اسمه وPredefinedType وأبعاد حقيقية.
- STL + model_manifest.json: مجسمات مربوطة برقم العنصر في المانيفست المرافق.
- PDF: مسقط + سيكشن برسومات مرقمة (Label لكل عنصر) — يولّد بـ matplotlib من نفس الهندسة.
كل الصيغ من نفس المانيفست فالمحاكاة والملفات متطابقة دائمًا.
"""
import json, math, os, uuid

LAYER_BY_TYPE = {
    "wall": "MF-WALLS", "column": "MF-COLUMNS", "stair": "MF-STAIRS",
    "door": "MF-OPENINGS", "window": "MF-OPENINGS", "slab": "MF-SLABS",
    "rebar": "MF-REBAR", "beam": "MF-BEAMS",
}


def _layers(doc):
    for name in list(LAYER_BY_TYPE.values()) + ["MF-SECTION", "MF-TAGS", "MF-OTHER"]:
        if name not in doc.layers:
            doc.layers.add(name)


def _attribs_for(el):
    d = el.get("dimensions", {})
    att = [
        ("ID", el["id"]), ("NAME", el.get("name", "")), ("TYPE", el.get("type", "")),
        ("CATEGORY", el.get("category_ar", el.get("type", ""))),
        ("LEVEL", el.get("level", "")), ("MATERIAL", el.get("material", "")),
        ("HOST", el.get("host_id", "") or "-"),
        ("LENGTH", str(d.get("length", el.get("length", "")))),
        ("HEIGHT", str(d.get("height", el.get("height", "")))),
    ]
    if el["type"] == "rebar":
        att += [("DIAMETER", str(d.get("diameter_mm", ""))),
                ("SHAPE", str(d.get("shape_code", ""))),
                ("QTY", str(d.get("quantity", "")))]
    return att


def _ensure_block(doc):
    if "MF_ELEM" in doc.blocks:
        return
    blk = doc.blocks.new(name="MF_ELEM")
    # هندسة مرجعية داخل البلوك: خط أفقي بطول 1 (يُمدّد بمقياس الإدراج) + دائرة للعناصر النقطية
    blk.add_line((0, 0), (1, 0))
    blk.add_circle((0, 0), 0.15)
    for tag, _ in [("ID", ""), ("NAME", ""), ("TYPE", ""), ("CATEGORY", ""), ("LEVEL", ""),
                   ("MATERIAL", ""), ("HOST", ""), ("LENGTH", ""), ("HEIGHT", ""),
                   ("DIAMETER", ""), ("SHAPE", ""), ("QTY", "")]:
        blk.add_attdef(tag, (0, 0), height=0.12, dxfattribs={"tag": tag, "text": ""})


def _insert_elem(msp, doc, el, x, y, sx=1.0, sy=1.0, rot=0.0, lay=None):
    lay = lay or LAYER_BY_TYPE.get(el["type"], "MF-OTHER")
    ins = msp.add_blockref("MF_ELEM", (x, y),
                           dxfattribs={"layer": lay, "xscale": sx, "yscale": sy, "rotation": rot})
    attmap = dict(_attribs_for(el))
    # ezdxf لا يورّث ATTDEF تلقائيًا عند القراءة — نضيف ATTRIB صريح لكل إدراج
    existing = {a.dxf.tag: a for a in ins.attribs}
    for tag, val in _attribs_for(el):
        txt = str(val)[:120]
        if tag in existing:
            existing[tag].dxf.text = txt
        else:
            ins.add_attrib(tag, txt, (x, y), dxfattribs={"height": 0.12, "layer": lay})
    # XDATA برقم العنصر — يفضل مربوطًا بالكائن حتى بعد الانفجار الظاهري
    try:
        ins.set_xdata("MFAN", [(1000, el["id"]), (1000, el.get("name", "")), (1000, el["type"])])
    except Exception:
        pass
    return ins


def _mid(el):
    if "x" in el:
        return el["x"], el["y"]
    g = el.get("geometry", {})
    if g.get("kind") == "point":
        return g["x"], g["y"]
    if g.get("kind") == "segment":
        return (g["x1"] + g["x2"]) / 2, (g["y1"] + g["y2"]) / 2
    return (el["x1"] + el["x2"]) / 2, (el["y1"] + el["y2"]) / 2


def write_model_dxf(plan, path):
    """DXF كائنات: LWPOLYLINE مغلقة للحوائط/البلاطات + بلوك MF_ELEM بـ ATTRIB لكل عنصر (لا LINE عمياء)."""
    import ezdxf
    doc = ezdxf.new("R2010")
    doc.units = ezdxf.units.M
    _layers(doc)
    _ensure_block(doc)
    msp = doc.modelspace()
    for el in plan["elements"]:
        lay = LAYER_BY_TYPE.get(el["type"], "MF-OTHER")
        if "x1" in el and el["type"] in ("wall", "slab"):
            # حائط/بلاطة كشريط مغلق بسمك حقيقي
            x1, y1, x2, y2 = el["x1"], el["y1"], el["x2"], el["y2"]
            L = math.hypot(x2 - x1, y2 - y1) or 1.0
            t = float(el.get("dimensions", {}).get("thickness", 0.2 if el["type"] == "wall" else 0.25))
            nx, ny = -(y2 - y1) / L * t / 2, (x2 - x1) / L * t / 2
            msp.add_lwpolyline([(x1 - nx, y1 - ny), (x2 - nx, y2 - ny), (x2 + nx, y2 + ny), (x1 + nx, y1 + ny)],
                               close=True, dxfattribs={"layer": lay})
            mx, my = _mid(el)
            ang = math.degrees(math.atan2(y2 - y1, x2 - x1))
            _insert_elem(msp, doc, el, mx, my, sx=L, sy=1.0, rot=ang, lay=lay)
        elif "x1" in el:
            x1, y1, x2, y2 = el["x1"], el["y1"], el["x2"], el["y2"]
            L = math.hypot(x2 - x1, y2 - y1) or 1.0
            ang = math.degrees(math.atan2(y2 - y1, x2 - x1))
            _insert_elem(msp, doc, el, x1, y1, sx=L, sy=1.0, rot=ang, lay=lay)
        elif "x" in el:
            _insert_elem(msp, doc, el, el["x"], el["y"], sx=float(el.get("sx", 1) or 1),
                         sy=float(el.get("sy", 1) or 1), rot=float(el.get("rot", 0) or 0), lay=lay)
        elif el.get("geometry", {}).get("kind") == "segment":
            g = el["geometry"]
            x1, y1, x2, y2 = g["x1"], g["y1"], g["x2"], g["y2"]
            L = math.hypot(x2 - x1, y2 - y1) or float(el.get("length", 1.0) or 1.0)
            ang = math.degrees(math.atan2(y2 - y1, x2 - x1)) if (x2 - x1 or y2 - y1) else 0.0
            _insert_elem(msp, doc, el, x1, y1, sx=L, sy=1.0, rot=ang, lay=lay)
        elif el.get("geometry", {}).get("kind") == "point":
            g = el["geometry"]
            _insert_elem(msp, doc, el, g["x"], g["y"], lay=lay)
        # وسام نصي برقم العنصر على طبقة TAGS (قابل للإخفاء)
        mx, my = _mid(el)
        msp.add_text(el["id"], dxfattribs={"layer": "MF-TAGS", "height": 0.18}).set_placement((mx, my))
    doc.saveas(path)
    return path


def write_section_dxf(plan, path):
    """سيكشن جانبي موسوم: X أفقي × Z رأسي، كل عنصر مستطيل/درجة + بلوك ATTRIB + وسم رقم."""
    import ezdxf
    doc = ezdxf.new("R2010")
    doc.units = ezdxf.units.M
    _layers(doc)
    _ensure_block(doc)
    msp = doc.modelspace()
    h = float(plan.get("wall_height", 3.0))
    stair_run = 0
    for el in plan["elements"]:
        t = el["type"]
        lay = LAYER_BY_TYPE.get(t, "MF-SECTION")
        if "x1" in el:
            x1, x2 = el["x1"], el["x2"]
            if t == "stair":
                z = 0.175 * (stair_run + 1)
                msp.add_lwpolyline([(x1, z), (x2, z), (x2, z + 0.175)], dxfattribs={"layer": lay})
                stair_run += 1
                zz = z
            elif t == "column":
                msp.add_lwpolyline([(x1, 0), (x2, 0), (x2, h), (x1, h)], close=True, dxfattribs={"layer": lay})
                zz = h / 2
            else:
                top = h if t == "wall" else h * 0.8
                msp.add_lwpolyline([(x1, 0), (x2, 0), (x2, top), (x1, top)], close=True, dxfattribs={"layer": lay})
                zz = top / 2
            _insert_elem(msp, doc, el, (x1 + x2) / 2, zz, lay=lay)
            msp.add_text(el["id"], dxfattribs={"layer": "MF-TAGS", "height": 0.18}).set_placement(((x1 + x2) / 2, zz + 0.15))
        elif "x" in el:
            x = el["x"]
            w = 0.3 if t == "column" else 0.2
            msp.add_lwpolyline([(x - w / 2, 0), (x + w / 2, 0), (x + w / 2, h), (x - w / 2, h)],
                               close=True, dxfattribs={"layer": lay})
            _insert_elem(msp, doc, el, x, h / 2, lay=lay)
    try:
        ext = plan.get("extents") or [0, 0, 10, 10]
        msp.add_line((ext[0] - 1, 0), (ext[2] + 1, 0), dxfattribs={"layer": "MF-SECTION"})
        msp.add_line((ext[0] - 1, h), (ext[2] + 1, h), dxfattribs={"layer": "MF-SECTION"})
    except Exception:
        pass
    doc.saveas(path)
    return path


def _box_faces(x1, y1, x2, y2, z1, z2):
    v = [(x1, y1, z1), (x2, y1, z1), (x2, y2, z1), (x1, y2, z1),
         (x1, y1, z2), (x2, y1, z2), (x2, y2, z2), (x1, y2, z2)]
    f = [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6), (0, 4, 5), (0, 5, 1),
         (1, 5, 6), (1, 6, 2), (2, 6, 7), (2, 7, 3), (3, 7, 4), (3, 4, 0)]
    return [(v[a], v[b], v[c]) for a, b, c in f]


def _element_box(el, h, stair_state):
    """صندوق العنصر (x1,y1,x2,y2,z1,z2) أو None — مشترك بين STL ومانيفست STL."""
    t = el["type"]
    # عناصر التسليح هندستها في geometry (قد تكون نقطة أو خطًا رأسيًا بنفس النقطة أفقيًا)
    g = el.get("geometry", {})
    if t == "rebar":
        d = float(el.get("dimensions", {}).get("diameter_mm", 12)) / 1000.0
        length = float(el.get("dimensions", {}).get("length_each_m", el.get("length", 1.0)) or 1.0)
        if g.get("kind") == "point":
            x, y = g["x"], g["y"]
            return (x - d / 2, y - d / 2, x + d / 2, y + d / 2, 0.05, 0.05 + d)
        if g.get("kind") == "segment":
            x1, y1, x2, y2 = g["x1"], g["y1"], g["x2"], g["y2"]
            if math.hypot(x2 - x1, y2 - y1) < 1e-6:
                # سيخ عمود طولي: طوله رأسي (Z) ومقطعه عند نقطة المضيف
                return (x1 - d / 2, y1 - d / 2, x1 + d / 2, y1 + d / 2, 0.0, min(length, h + 0.6))
            return (min(x1, x2) - d / 2, min(y1, y2) - d / 2, max(x1, x2) + d / 2, max(y1, y2) + d / 2, 0.05, 0.05 + d)
    if "x1" in el and "x2" in el:
        x1, y1, x2, y2 = el["x1"], el["y1"], el["x2"], el["y2"]
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy)
        if L < 1e-6:
            return None
        thick = float(el.get("dimensions", {}).get("thickness", 0.2 if t == "wall" else 0.1))
        nx, ny = -dy / L * thick / 2, dx / L * thick / 2
        bx1, bx2 = min(x1 - abs(nx), x2 - abs(nx)), max(x1 + abs(nx), x2 + abs(nx))
        by1, by2 = min(y1 - abs(ny), y2 - abs(ny)), max(y1 + abs(ny), y2 + abs(ny))
        if t == "stair":
            z1 = 0.175 * stair_state[0]; stair_state[0] += 1
            return (bx1, by1, bx2, by2, z1, z1 + 0.175)
        if t in ("wall", "column"):
            return (bx1, by1, bx2, by2, 0, h)
        if t == "slab":
            tt = float(el.get("dimensions", {}).get("thickness", 0.25))
            return (bx1, by1, bx2, by2, h - tt, h)
        if t == "rebar":
            d = float(el.get("dimensions", {}).get("diameter_mm", 12)) / 1000.0
            return (bx1, by1 - d / 2, bx2, by2 + d / 2, 0.05, 0.05 + d)
        return (bx1, by1, bx2, by2, 0, h * 0.5)
    if "x" in el:
        x, y = el["x"], el["y"]
        if t == "column":
            sec = el.get("dimensions", {})
            w, dp = float(sec.get("width", 0.3)), float(sec.get("depth", 0.6))
            return (x - w / 2, y - dp / 2, x + w / 2, y + dp / 2, 0, h)
        if t == "rebar":
            d = float(el.get("dimensions", {}).get("diameter_mm", 8)) / 1000.0
            return (x - d / 2, y - d / 2, x + d / 2, y + d / 2, 0.05, 0.05 + d)
    return None


def write_stl(plan, path):
    """STL + مانيفست JSON مرافق (model_manifest.json) يربط كل جزء برقم/اسم العنصر."""
    h = float(plan.get("wall_height", 3.0))
    tris, parts = [], []
    stair_state = [0]
    for el in plan["elements"]:
        box = _element_box(el, h, stair_state)
        if not box:
            continue
        tris += _box_faces(*box)
        parts.append({"id": el["id"], "name": el.get("name", ""), "type": el["type"],
                      "bbox": [round(v, 4) for v in box]})
    with open(path, "w", encoding="ascii", errors="ignore") as f:
        f.write("solid MaktabFannyModel\n")
        for a, b, c in tris:
            ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
            vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
            nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
            ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            f.write(f" facet normal {nx/ln:.6g} {ny/ln:.6g} {nz/ln:.6g}\n  outer loop\n")
            for p in (a, b, c):
                f.write(f"   vertex {p[0]:.6g} {p[1]:.6g} {p[2]:.6g}\n")
            f.write("  endloop\n endfacet\n")
        f.write("endsolid MaktabFannyModel\n")
    man = os.path.join(os.path.dirname(os.path.abspath(path)), "model_manifest.json")
    with open(man, "w", encoding="utf-8") as f:
        json.dump({"source": plan.get("source"), "stl": os.path.basename(path),
                   "parts": parts, "elements": plan["elements"], "extents": plan["extents"], "note": "كل جزء في STL مربوط برقم واسم العنصر هنا — نفس أرقام المحاكاة وIFC وExcel."},
                  f, ensure_ascii=False, indent=1)
    return path


IFC_TYPE = {"wall": "IFCWALL", "column": "IFCCOLUMN", "slab": "IFCSLAB",
            "stair": "IFCSTAIR", "door": "IFCDOOR", "window": "IFCWINDOW",
            "rebar": "IFCREINFORCINGBAR", "beam": "IFCBEAM"}


def _ifc_escape(s):
    return str(s or "").replace("'", "''")


def write_ifc(plan, path):
    """IFC4 كائنات مصنفة: Tag=رقم العنصر، Name=اسمه، PredefinedType، وأبعاد من المانيفست."""
    h = float(plan.get("wall_height", 3.0))
    L = []
    nid = [100]

    def nid_next():
        nid[0] += 1
        return nid[0]

    def guid():
        return uuid.uuid4().hex[:22].upper()

    ts = "2026-12-30T00:00:00"
    L.append("ISO-10303-21;")
    L.append("HEADER;")
    L.append("FILE_DESCRIPTION(('ViewDefinition [ReferenceView]'),'2;1');")
    L.append(f"FILE_NAME('{_ifc_escape(os.path.basename(path))}','{ts}',('MaktabFannyAgent'),('Maktab Fanny Agent'),'','','');")
    L.append("FILE_SCHEMA(('IFC4'));")
    L.append("ENDSEC;")
    L.append("DATA;")
    # سياق ووحدات ومشروع/طابق بمعرّفات ثابتة صغيرة
    L.append(f"#1=IFCOWNERHISTORY(#2,#3,$,.ADDED.,$,$,$,{ts});")
    L.append("#2=IFCPERSON($,'MaktabFanny','Agent',$,$,$,$,$);")
    L.append("#3=IFCORGANIZATION($,'Maktab Fanny Agent',$,$,$);")
    L.append("#10=IFCSIUNIT(*,.LENGTHUNIT.,.MILLI.,.METRE.);")
    L.append("#11=IFCAXIS2PLACEMENT3D(#12,$,$);")
    L.append("#12=IFCCARTESIANPOINT((0.,0.,0.));")
    L.append("#13=IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1E-05,#11,$);")
    L.append("#14=IFCUNITASSIGNMENT((#10));")
    L.append(f"#15=IFCPROJECT('{guid()}',$,'MaktabFanny Model',$,#13,#14,(),#10);")
    storey = nid_next()
    L.append(f"#{storey}=IFCBUILDINGSTOREY('{guid()}',#1,'{_ifc_escape(plan.get('default_level','Level 1'))}',$,$,$,$,.ELEMENT.,0.);")
    stair_state = [0]
    for el in plan["elements"]:
        t = el["type"]
        if t not in IFC_TYPE:
            continue
        box = _element_box(el, h, stair_state)
        if not box:
            continue
        bx1, by1, bx2, by2, bz1, bz2 = box
        cx, cy = (bx1 + bx2) / 2, (by1 + by2) / 2
        wdt, dep, hh = max(bx2 - bx1, 0.01), max(by2 - by1, 0.01), max(bz2 - bz1, 0.01)
        pt = nid_next(); ax = nid_next(); pl = nid_next(); prof = nid_next(); solid = nid_next(); rep = nid_next(); eid = nid_next()
        L.append(f"#{pt}=IFCCARTESIANPOINT(({cx:.4f},{cy:.4f},{bz1:.4f}));")
        L.append(f"#{ax}=IFCAXIS2PLACEMENT3D(#{pt},$,$);")
        L.append(f"#{pl}=IFCLOCALPLACEMENT(#{storey},#{ax});")
        L.append(f"#{prof}=IFCRECTANGLEPROFILEDEF(.AREA.,$,{wdt:.4f},{dep:.4f});")
        L.append(f"#{solid}=IFCEXTRUDEDAREASOLID(#{prof},#11,.POSITIVE_Z,{hh:.4f});")
        L.append(f"#{rep}=IFCSHAPEREPRESENTATION(#{13},'Body','SweptSolid',(#{solid}));")
        pre = {"wall": "STANDARD", "column": "COLUMN", "slab": "FLOOR", "stair": "NOTDEFINED",
               "door": "DOOR", "window": "WINDOW", "rebar": "STRAIGHT", "beam": "BEAM"}.get(t, "NOTDEFINED")
        name = _ifc_escape(el.get("name", el["id"]))
        L.append(f"#{eid}={IFC_TYPE[t]}('{guid()}',#1,'{name}','','{el['id']}',#{pl},#{rep},'','.{pre}.');")
    L.append("ENDSEC;")
    L.append("END-ISO-10303-21;")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    return path


def write_pdf(plan, path):
    """PDF مسقط + سيكشن موسومة برقم كل عنصر (matplotlib) — من نفس الهندسة."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    h = float(plan.get("wall_height", 3.0))
    colors = {"wall": "#7FD4FF", "column": "#FFB86B", "stair": "#FF8FA3", "door": "#9BE15D",
              "window": "#6BE3D4", "slab": "#C9B8FF", "rebar": "#FF6B6B", "line": "#A9C3DA",
              "grid": "#5B7186", "dimension": "#8AA0B4", "annotation": "#D9E8F5"}
    fig, axes = plt.subplots(1, 2, figsize=(16, 9))
    fig.suptitle(f"MaktabFanny — {plan.get('source','')} (tagged objects)", fontsize=13)
    ax = axes[0]
    ax.set_title("Plan (top view) — every tag = element ID")
    ax.set_facecolor("#0E2238")
    stair_run = 0
    for el in plan["elements"]:
        c = colors.get(el["type"], "#A9C3DA")
        if "x1" in el:
            ax.plot([el["x1"], el["x2"]], [el["y1"], el["y2"]], color=c, lw=1.6)
            mx, my = (el["x1"] + el["x2"]) / 2, (el["y1"] + el["y2"]) / 2
        elif "x" in el:
            ax.plot(el["x"], el["y"], marker="s", color=c, ms=6)
            mx, my = el["x"], el["y"]
        else:
            continue
        ax.annotate(el["id"], (mx, my), fontsize=5.5, color="#FFE082")
    ax.set_aspect("equal")
    ax2 = axes[1]
    ax2.set_title("Section (side view X-Z) — tagged")
    ax2.set_facecolor("#0E2238")
    for el in plan["elements"]:
        c = colors.get(el["type"], "#A9C3DA")
        if "x1" in el:
            x1, x2 = el["x1"], el["x2"]
            if el["type"] == "stair":
                z = 0.175 * (stair_run + 1); stair_run += 1
                ax2.plot([x1, x2, x2], [z, z, z + 0.175], color=c, lw=1.6)
                zz = z
            elif el["type"] == "column":
                ax2.plot([x1, x2, x2, x1, x1], [0, 0, h, h, 0], color=c, lw=1.6); zz = h / 2
            else:
                top = h if el["type"] == "wall" else h * 0.8
                ax2.plot([x1, x2, x2, x1, x1], [0, 0, top, top, 0], color=c, lw=1.4); zz = top / 2
            ax2.annotate(el["id"], ((x1 + x2) / 2, zz), fontsize=5.5, color="#FFE082")
        elif "x" in el:
            x = el["x"]; w = 0.3 if el["type"] == "column" else 0.2
            ax2.plot([x - w / 2, x + w / 2, x + w / 2, x - w / 2, x - w / 2], [0, 0, h, h, 0], color=c, lw=1.4)
            ax2.annotate(el["id"], (x, h / 2), fontsize=5.5, color="#FFE082")
    ax2.set_aspect("equal")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return path


def write_rebar_excel(plan, path):
    """Excel المقايسة + جدول التسليح (رقم السيخ | الاسم | القطر | الطول | الشكل | العدد | الطول الكلي | الوزن | المضيف)."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = "جدول التسليح"
    hdr = ["رقم السيخ", "الاسم", "القطر (مم)", "طول السيخ (م)", "شكل الثنية", "العدد",
           "الطول الكلي (م)", "الوزن الكلي (كجم)", "العنصر المضيف (رقم)", "اسم المضيف", "نوع المضيف", "الدور"]
    fill = PatternFill("solid", fgColor="FCE4D6")
    for c, htxt in enumerate(hdr, start=1):
        cell = ws.cell(row=1, column=c, value=htxt)
        cell.font = Font(bold=True)
        cell.fill = fill
        cell.alignment = Alignment(horizontal="center")
    sched = plan.get("rebar_schedule") or []
    if not sched:
        ws.cell(row=2, column=1, value="لا يوجد تسليح مولّد — أضف قواعد في config.json > rebar_rules أو ارسم طبقات تسليح في اللوحة.")
    r = 2
    for s in sched:
        vals = [s["id"], s["name"], s["diameter"], s["length_each"], s["shape"], s["quantity"],
                s["total_length"], s["total_weight"], s["host_id"], s["host_name"], s["host_type"], plan.get("default_level", "Level 1")]
        for c, v in enumerate(vals, start=1):
            ws.cell(row=r, column=c, value=v)
        r += 1
    if sched:
        ws.cell(row=r, column=1, value="الإجمالي").font = Font(bold=True)
        ws.cell(row=r, column=7, value=round(sum(s["total_length"] for s in sched), 3)).font = Font(bold=True)
        ws.cell(row=r, column=8, value=round(sum(s["total_weight"] for s in sched), 3)).font = Font(bold=True)
    from openpyxl.utils import get_column_letter
    for i, w in enumerate([12, 14, 11, 13, 22, 8, 14, 15, 16, 18, 12, 12], start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    wb.save(path)
    return path


EXPORTERS = {
    "section": ("section.dxf", write_section_dxf),
    "model": ("model.dxf", write_model_dxf),
    "stl": ("model.stl", write_stl),
    "ifc": ("model.ifc", write_ifc),
    "pdf": ("model_tagged.pdf", write_pdf),
    "rebar_xlsx": ("rebar_schedule.xlsx", write_rebar_excel),
}
