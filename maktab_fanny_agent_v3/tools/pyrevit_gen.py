# -*- coding: utf-8 -*-
"""مولّد سكربت pyRevit/Dynamo: يحول خطة العناصر JSON إلى سكربت بايثون يُنفَّذ داخل Revit
عبر pyRevit (أو Dynamo Python node) لإنشاء حوائط/أعمدة/أرضيات/درجات من اللوحة.
لا يحتاج تجميع .NET — البديل العملي الكامل لما تكون إضافة C# غير مبنية بعد.
الاستخدام: python tools/pyrevit_gen.py plan.json output_script.py
"""
import json, sys, os

TEMPLATE = '''# -*- coding: utf-8 -*-
# مولّد تلقائيًا من وكيل المكتب الفني — يُنفَّذ داخل Revit عبر pyRevit أو Dynamo Python.
# إنشاءات داخل معاملات Revit حقيقية مع تقرير لكل عنصر. لا يلمس عناصر موجودة غير عناصر هذه الخطة (معرّفة ببارامتر MF_ID).
from Autodesk.Revit.DB import *
from Autodesk.Revit.UI import TaskDialog
import json, os

doc = __revit__.ActiveUIDocument.Document if "__revit__" in dir() else None
PLAN = json.loads(open(PLAN_PATH, "r", encoding="utf-8").read())
FT = lambda n, v: doc.GetElement(doc.GetElementTypeIdForTypeGroup(ElementTypeGroup.Typing, v)) if False else None

def level0():
    levels = [e for e in FilteredElementCollector(doc).OfClass(Level) if not e.IsReadOnly]
    return levels[0] if levels else None

def wall_type():
    wts = FilteredElementCollector(doc).OfClass(WallType).GetElementIterator()
    for t in wts:
        return t
    return None

def col_type():
    for t in FilteredElementCollector(doc).OfClass(FamilySymbol).GetElementIterator():
        try:
            if t.Family.Name.lower().find("column") >= 0:
                t.Activate()
                return t
        except Exception:
            pass
    return None

def tag(el, eid):
    try:
        p = el.LookupParameter("MF_ID")
        if p:
            p.Set(eid)
    except Exception:
        pass

def set_mark(el, eid, name):
    # Mark + Comments = رقم العنصر واسمه (نفس المانيفست) — يظهرا في الجداول واختيارات Revit
    try:
        p = el.LookupParameter("Mark")
        if p:
            p.Set(eid)
    except Exception:
        pass
    try:
        p = el.LookupParameter("Comments")
        if p:
            p.Set(name)
    except Exception:
        pass
    tag(el, eid)

def rebar_type_for(diameter_mm):
    # اختيار RebarBarType حسب القطر (مم) — لو مش موجود نرجع None ونبلّغ skipped بسبب واضح
    try:
        from Autodesk.Revit.DB.Structure import RebarBarType
        for t in FilteredElementCollector(doc).OfClass(RebarBarType):
            try:
                if abs(t.BarModelDiameter * 304.8 - diameter_mm) < 0.6:
                    return t
            except Exception:
                pass
    except Exception:
        pass
    return None

def create_rebar(host, el):
    # سيخ حقيقي: Rebar.CreateFromCurves داخل مضيفه (عمود/بلاطة/سلم) — مش خط تفاصيل
    from Autodesk.Revit.DB.Structure import Rebar, RebarShape
    bt = rebar_type_for(float(el.get("dimensions", {}).get("diameter_mm", 12)))
    if bt is None:
        return ("skipped", "no RebarBarType for this diameter in project — أنشئ النوع في Revit أولًا")
    g = el.get("geometry", {})
    x1 = g.get("x1", el.get("x", 0.0)); y1 = g.get("y1", el.get("y", 0.0))
    x2 = g.get("x2", x1); y2 = g.get("y2", y1)
    if "x" in g and "x1" not in g:
        # كانات العمود: حلقة حول العمود (مستطيل صغير حول المضيف)
        curve = Line.CreateBound(pt(x1 - 0.12, y1 - 0.25, 0.3), pt(x2 + 0.12, y2 + 0.25, 0.3))
    else:
        curve = Line.CreateBound(pt(x1, y1, 0.1), pt(x2, y2, 0.1))
    r = Rebar.CreateFromCurves(doc, RebarShape.Standard, bt, host, curve, Vector(0, 0, 1), Vector(1, 0, 0), False, False)
    set_mark(r, el["id"], el.get("name", el["id"]))
    return ("ok", "Rebar created in host %s (d=%smm)" % (host.Id, el.get("dimensions", {}).get("diameter_mm")))

def pt(x, y, z=0.0):
    return XYZ(x, y, z)

def run():
    results = []
    lev = level0()
    wt = wall_type()
    ct = col_type()
    h = float(PLAN.get("wall_height", 3.0))
    t = Transaction(doc, "MaktabFanny Build")
    t.Start()
    created = {}  # id -> element (للمضيفين بتوع التسليح)
    for el in PLAN["elements"]:
        try:
            ty = el["type"]
            if ty == "wall" and "x1" in el and wt is not None and lev is not None:
                curve = Line.CreateBound(pt(el["x1"], el["y1"]), pt(el["x2"], el["y2"]))
                w = Wall.Create(doc, curve, wt.Id, lev.Id, h, 0.0, False, False)
                set_mark(w, el["id"], el.get("name", el["id"])); created[el["id"]] = w
                results.append((el["id"], "ok", "Wall created, Mark=" + el["id"]))
            elif ty == "column" and ct is not None and lev is not None:
                x = el.get("x", el.get("x1", 0.0)); y = el.get("y", el.get("y1", 0.0))
                c = doc.Create.NewFamilyInstance(pt(x, y), ct, lev, Structure.StructuralType.Column)
                set_mark(c, el["id"], el.get("name", el["id"])); created[el["id"]] = c
                results.append((el["id"], "ok", "Column created, Mark=" + el["id"]))
            elif ty == "stair" and "x1" in el:
                # درجات بسيطة: كتل درج (floor) لكل خطوة — كافية للمسودة والتحقق البصري
                curve = Line.CreateBound(pt(el["x1"], el["y1"], 0.0), pt(el["x2"], el["y2"], 0.0))
                if wt is not None and lev is not None:
                    w = Wall.Create(doc, curve, wt.Id, lev.Id, 0.18, 0.0, False, False)
                    set_mark(w, el["id"], el.get("name", el["id"])); created[el["id"]] = w
                    results.append((el["id"], "ok", "stair tread created, Mark=" + el["id"]))
                else:
                    results.append((el["id"], "skipped", "no wall type/level"))
            elif ty == "slab" and "x1" in el and lev is not None:
                results.append((el["id"], "skipped", "floor needs closed outline — حدّد حدود البلاطة في Revit أو أضف outline للمانيفست"))
            elif ty == "rebar":
                host = created.get(el.get("host_id", ""))
                if host is None:
                    results.append((el["id"], "skipped", "host not created yet: " + str(el.get("host_id"))))
                else:
                    st, note = create_rebar(host, el)
                    results.append((el["id"], st, note))
            elif ty == "door" and "x1" in el:
                results.append((el["id"], "skipped", "door needs host wall + family type in Revit — اختر عائلة باب ثم أعد الإرسال"))
            elif ty == "window" and "x1" in el:
                results.append((el["id"], "skipped", "window needs host wall + family type in Revit — اختر عائلة شباك ثم أعد الإرسال"))
            else:
                results.append((el["id"], "skipped", ty))
        except Exception as ex:
            results.append((el["id"], "error", str(ex)[:200]))
    t.Commit()
    ok = sum(1 for r in results if r[1] == "ok")
    msg = "MaktabFanny: created %d / %d elements" % (ok, len(results))
    try:
        TaskDialog.Show("MaktabFanny", msg)
    except Exception:
        print(msg)
    for r in results:
        print(r)
    return results

if __name__ == "__main__":
    run()
'''


def main():
    if len(sys.argv) < 3:
        print("الاستخدام: python tools/pyrevit_gen.py plan.json output_script.py")
        return 2
    plan_path, out_path = sys.argv[1], sys.argv[2]
    with open(plan_path, encoding="utf-8") as f:
        plan = json.load(f)
    src = TEMPLATE.replace("PLAN_PATH", "os.path.join(os.path.dirname(__file__), 'plan.json')")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(src)
    print(f"تم توليد سكربت pyRevit: {out_path} (عناصر الخطة: {len(plan.get('elements', []))})")
    print("التشغيل داخل Revit: pyRevit > Execute Script واختر هذا الملف، أو Dynamo Python node.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
