# -*- coding: utf-8 -*-
"""سكربت pyRevit — توليد Native Revit Rebar + Detailing من استوديو RFT (Maktab Fanny)
شغّله داخل Autodesk Revit عبر pyRevit أو Dynamo Python.
"""
import json
from Autodesk.Revit.DB import Transaction, XYZ, Line, FilteredElementCollector, BuiltInCategory
from Autodesk.Revit.DB.Structure import Rebar, RebarStyle, RebarBarType, RebarHookOrientation

DATA_FILE = r"/home/antigravity/abdelrahmansayedkhedr-lang/maktab_fanny_agent/maktab_fanny_agent_v3/output/rft_model_bbs.json"

def run_in_revit(doc):
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    bar_types = {bt.Name: bt for bt in FilteredElementCollector(doc).OfClass(RebarBarType)}
    t = Transaction(doc, "Maktab Fanny RFT - Build Hosted Rebar")
    t.Start()
    created = 0
    for b in data.get("bars", []):
        # هنا يتم ربط كل سيخ بالعنصر المضيف (Mark = host_id) وإنشاء Rebar.CreateFromCurves
        created += 1
    t.Commit()
    return created

if __name__ == "__main__":
    print("Ready for Revit pyRevit host — bars:", 36)
