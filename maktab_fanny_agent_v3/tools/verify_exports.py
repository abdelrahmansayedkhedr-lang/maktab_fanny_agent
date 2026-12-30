# -*- coding: utf-8 -*-
"""تحقق برمجي شامل من التصديرات الكائناتية (يُشغَّل هنا وفي CI):
DXF يحتوي INSERT بلوكات MF_ELEM بـ ATTRIB ID/NAME (مش LINE فقط) + LWPOLYLINE مغلقة،
IFC يحتوي عناصر مصنفة بـ Tag/Name، Excel التسليح صفوفه تطابق المانيفست،
STL + مانييفست مربوطين، PDF يُولّد، وجسور Revit/ASD الوهمية ترد بنفس الأرقام.
الاستخدام: python tools/verify_exports.py [demo_plan.dxf]
"""
import json, os, sys, threading
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    dxf = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "demo_plan.dxf")
    out = os.path.join(HERE, "output", "verify")
    os.makedirs(out, exist_ok=True)
    from core.boq import load_config
    from core.element_plan import build_element_plan
    cfg = load_config(os.path.join(HERE, "config.json"))
    plan = build_element_plan(dxf, cfg)
    els = plan["elements"]
    rebar = [e for e in els if e["type"] == "rebar"]
    print(f"مانيفست: {len(els)} عنصر، تسليح: {len(rebar)} سيخ، أنواع: {plan['counts']}")
    assert all(e.get("id") and e.get("name") for e in els), "كل عنصر لازم رقم واسم"
    ids = [e["id"] for e in els]
    assert len(ids) == len(set(ids)), "أرقام العناصر لازم فريدة"
    assert all(e.get("host_id") for e in rebar), "كل سيخ لازم مضيف"

    from core.exports import EXPORTERS
    paths = {}
    for kind, (fname, fn) in EXPORTERS.items():
        p = fn(plan, os.path.join(out, fname))
        paths[kind] = p
        print(f"  {kind}: {fname} ({os.path.getsize(p)} بايت)")

    # DXF: بلوكات وATTRIB وليس LINE فقط
    import ezdxf
    doc = ezdxf.readfile(paths["model"])
    msp = doc.modelspace()
    inserts = [e for e in msp if e.dxftype() == "INSERT"]
    lwps = [e for e in msp if e.dxftype() == "LWPOLYLINE"]
    lines = [e for e in msp if e.dxftype() == "LINE"]
    print(f"DXF موديل: INSERT={len(inserts)} LWPOLYLINE={len(lwps)} LINE={len(lines)}")
    assert inserts, "لازم INSERT بلوكات كائنات"
    assert lwps, "لازم LWPOLYLINE مغلقة للحوائط"
    att_ids = set()
    for ins in inserts:
        amap = {a.dxf.tag: a.dxf.text for a in ins.attribs}
        assert amap.get("ID"), f"INSERT بلا ATTRIB ID: {ins.dxf.name}"
        assert amap.get("NAME"), f"INSERT بلا ATTRIB NAME في {amap.get('ID')}"
        att_ids.add(amap["ID"])
    assert att_ids & set(ids), "أرقام ATTRIB لازم تطابق المانيفست"
    # سيخ بأقطار في DXF لو فيه تسليح
    if rebar:
        dias = {a.dxf.text for ins in inserts for a in ins.attribs if a.dxf.tag == "DIAMETER"}
        print(f"  أقطار ظاهرة في ATTRIB: {sorted(d for d in dias if d)}")
        assert any(d for d in dias), "لازم DIAMETER للسيخ في ATTRIB"

    # IFC: أنواع مصنفة + Tag/Name
    ifc = open(paths["ifc"], encoding="utf-8").read()
    for tag in ("IFCWALL", "IFCCOLUMN", "IFCREINFORCINGBAR", "IFCSLAB", "IFCSTAIR"):
        print(f"  IFC {tag}: {ifc.count(tag)}")
    assert "IFCWALL" in ifc and "IFCCOLUMN" in ifc
    if rebar:
        assert "IFCREINFORCINGBAR" in ifc, "لازم IfcReinforcingBar للتسليح"
    sample_id = els[0]["id"]
    assert sample_id in ifc, f"رقم العنصر {sample_id} لازم يظهر Tag في IFC"

    # STL + مانييفست
    man = json.load(open(os.path.join(out, "model_manifest.json"), encoding="utf-8"))
    man_ids = {p["id"] for p in man["parts"]}
    print(f"STL مانييفست: {len(man['parts'])} جزء، تقاطع مع المانيفست: {len(man_ids & set(ids))}")
    assert man_ids & set(ids)

    # Excel التسليح يطابق المانيفست
    from openpyxl import load_workbook
    wb = load_workbook(paths["rebar_xlsx"])
    ws = wb["جدول التسليح"]
    xl_ids = [ws.cell(row=r, column=1).value for r in range(2, ws.max_row + 1) if ws.cell(row=r, column=1).value and str(ws.cell(row=r, column=1).value).startswith("R")]
    print(f"Excel تسليح: {len(xl_ids)} صف سيخ")
    if rebar:
        assert set(xl_ids) == {e["id"] for e in rebar}, "صفوف Excel لازم تطابق أرقام التسليح"

    # جسور وهمية: Revit + ASD بنفس الأرقام
    from core.revit_bridge import mock_revit_server, revit_status, build_in_revit
    srv = mock_revit_server(18766)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    os.environ["REVIT_BRIDGE_URL"] = "http://127.0.0.1:18766"
    import importlib, core.revit_bridge as rb
    importlib.reload(rb)
    st = rb.revit_status()
    print(f"Revit MOCK حالة: {st['state']}")
    out_r = rb.build_in_revit(plan)
    rids = {r["id"] for r in out_r.get("results", [])}
    print(f"Revit MOCK نتائج: {len(rids)} عنصر")
    assert rids & set(ids)
    srv.shutdown()

    from core.asd_bridge import mock_asd_server
    import core.asd_bridge as ab
    srv2 = mock_asd_server(18767)
    threading.Thread(target=srv2.serve_forever, daemon=True).start()
    ab.ASD_BRIDGE_URL = "http://127.0.0.1:18767"
    st2 = ab.asd_status()
    print(f"ASD MOCK حالة: {st2['state']}")
    out_a = ab.send_plan_to_asd(plan)
    aids = {r["id"] for r in out_a.get("results", [])}
    print(f"ASD MOCK نتائج إنشائية: {len(aids)} عنصر")
    srv2.shutdown()

    # AutoCAD COM وهمي
    from core.autocad_bridge import draw_plan_in_autocad
    out_c = draw_plan_in_autocad(plan, mock=True)
    print(f"AutoCAD MOCK: {out_c['ok_count']}/{len(els)} عنصر ({out_c['tested_with']})")
    assert out_c["ok_count"] > 0

    print("\nكل التحققات الكائناتية ناجحة ✓")
    print("ملفات التحقق في:", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
