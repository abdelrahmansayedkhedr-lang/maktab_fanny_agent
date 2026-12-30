"""Explicit, single-drawing MCP capability. Callers cannot supply filesystem paths."""

from pathlib import Path
from uuid import uuid4
from core.boq import compute_boq, load_config, priced_rows
from core.dxf_reader import read_dxf
from core.element_plan import build_element_plan
from core.exports import EXPORTERS
from core.windows_detect import detect_windows_apps
from core.workspace_bridge import profiles
from monitoring.store import BASE


def enable(drawing, tools, grants, schemas):
    drawing = Path(drawing).resolve(strict=True)
    if drawing.suffix.lower() != ".dxf" or not drawing.is_file():
        raise ValueError("اختر ملف DXF")
    cfg = load_config(BASE / "config.json")

    def quantities(_):
        items, metrics = compute_boq(read_dxf(str(drawing)), cfg)
        rows, total = priced_rows(items, cfg)
        return dict(rows=rows, total=total, metrics=metrics)

    def export(args):
        filename, write = EXPORTERS[args["format"]]
        plan = build_element_plan(str(drawing), cfg)
        folder = BASE / "output" / "mcp" / uuid4().hex
        folder.mkdir(parents=True, exist_ok=False)
        target = Path(write(plan, str(folder / filename)))
        return dict(
            file=str(target.relative_to(BASE)),
            size=target.stat().st_size,
            counts=plan["counts"],
        )

    def bridge(_):
        return [
            {"id": k, "connected": v["connected"], "last_seen": v["last_seen"]}
            for k, v in profiles().items()
        ]

    extra = {
        "quantities": ("حصر وتسعير لوحة DXF المحددة عند بدء العملية", quantities),
        "export": ("تصدير ملف جديد في output/mcp دون استبدال ملفات", export),
        "platform": ("كشف المنصة والتطبيقات", lambda _: detect_windows_apps()),
        "bridge": ("قراءة حالة الوكلاء دون الرسائل", bridge),
    }
    tools.update(extra)
    for name in extra:
        schemas[name] = dict(
            type="object", properties={}, additionalProperties=False, required=[]
        )
    schemas["export"].update(
        properties={"format": {"type": "string", "enum": list(EXPORTERS)}},
        required=["format"],
    )
    grants["engineering"] = tuple(extra)
