# -*- coding: utf-8 -*-
"""كشف فعلي لتطبيقات وأدوات ويندوز الهندسية (Revit / AutoCAD / ASD / ODA / .NET / Python).
على لينكس أو أندرويد/Termux يُصرّح بوضوح أن الميزات متاحة فقط على ويندوز."""
import os
import shutil
import sys


def _find_windows_exe(patterns):
    hits = []
    if not sys.platform.startswith("win"):
        return hits
    roots = [
        os.environ.get("ProgramFiles", r"C:\Program Files"),
        os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
    ]
    for root in roots:
        if not root or not os.path.isdir(root):
            continue
        for rel in patterns:
            cand = os.path.join(root, rel)
            if os.path.exists(cand):
                hits.append(cand)
    return hits


def detect_windows_apps():
    """يعيد تقرير كشف صادق لتطبيقات ويندوز المطلوبة."""
    is_win = sys.platform.startswith("win")
    if not is_win:
        return {
            "platform": sys.platform,
            "is_windows": False,
            "message": "متاح فقط على ويندوز — الكشف المباشر لـ Revit وAutoCAD وASD غير مدعوم على هذا النظام.",
            "apps": {
                "revit": {"installed": False, "paths": [], "note": "متاح فقط على ويندوز"},
                "autocad": {"installed": False, "paths": [], "note": "متاح فقط على ويندوز"},
                "asd": {"installed": False, "paths": [], "note": "متاح فقط على ويندوز"},
                "oda_converter": {
                    "installed": bool(shutil.which("ODAFileConverter")),
                    "paths": [shutil.which("ODAFileConverter")] if shutil.which("ODAFileConverter") else [],
                    "note": "محول DWG إلى DXF" if shutil.which("ODAFileConverter") else "غير مثبت في PATH",
                },
            },
        }

    import winreg
    from core.revit_bridge import revit_status
    from core.asd_bridge import asd_status
    progids=[]
    with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT,"") as registry:
        for i in range(winreg.QueryInfoKey(registry)[0]):
            name=winreg.EnumKey(registry,i)
            if name.lower()=="autocad.application" or name.lower().startswith("autocad.application."):
                progids.append(name)
    revit_paths = _find_windows_exe([
        r"Autodesk\Revit 2026\Revit.exe",
        r"Autodesk\Revit 2025\Revit.exe",
        r"Autodesk\Revit 2024\Revit.exe",
        r"Autodesk\Revit 2023\Revit.exe",
        r"Autodesk\Revit 2022\Revit.exe",
    ])
    acad_paths = _find_windows_exe([
        r"Autodesk\AutoCAD 2026\acad.exe",
        r"Autodesk\AutoCAD 2025\acad.exe",
        r"Autodesk\AutoCAD 2024\acad.exe",
        r"Autodesk\AutoCAD 2023\acad.exe",
        r"Autodesk\AutoCAD 2022\acad.exe",
    ])
    asd_paths = _find_windows_exe([
        r"Autodesk\AutoCAD Structural Detailing 2015\acad.exe",
        r"Autodesk\AutoCAD Structural Detailing 2014\acad.exe",
        r"Autodesk\AutoCAD Structural Detailing 2013\acad.exe",
    ])
    oda_path = shutil.which("ODAFileConverter")
    oda_paths = [oda_path] if oda_path else _find_windows_exe([
        r"ODA\ODAFileConverter\ODAFileConverter.exe",
        r"ODA\ODAFileConverter 25.12.0\ODAFileConverter.exe",
    ])

    return {
        "platform": sys.platform,
        "is_windows": True,
        "autocad_progids":sorted(progids),
        "bridges":{"revit":revit_status(timeout=2),"asd":asd_status(timeout=2)},
        "message": "تم فحص تطبيقات ويندوز الفعلية.",
        "apps": {
            "revit": {"installed": bool(revit_paths), "paths": revit_paths, "note": "مثبّت" if revit_paths else "غير مثبت"},
            "autocad": {"installed": bool(acad_paths), "paths": acad_paths, "note": "مثبّت" if acad_paths else "غير مثبت"},
            "asd": {"installed": bool(asd_paths), "paths": asd_paths, "note": "مثبّت" if asd_paths else "غير مثبت"},
            "oda_converter": {"installed": bool(oda_paths), "paths": oda_paths, "note": "مثبّت" if oda_paths else "غير مثبت"},
        },
    }
