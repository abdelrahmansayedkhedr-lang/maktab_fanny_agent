# -*- coding: utf-8 -*-
"""يولّد لوحة DXF تجريبية (دور سكني بسيط) عشان تجرّب البرنامج فورًا."""
import ezdxf
from ezdxf.enums import TextEntityAlignment


def make_demo(path="demo_plan.dxf"):
    doc = ezdxf.new("R2010")
    doc.units = ezdxf.units.M  # متر
    msp = doc.modelspace()
    for lay, color in [("WALLS", 7), ("COLUMNS", 1), ("DOORS", 3), ("WINDOWS", 5), ("TEXT", 2), ("GRID", 8)]:
        doc.layers.add(lay, color=color)

    # حدود الدور 12م × 8م، سمك حائط خارجي 0.25
    t = 0.25
    rect = [(0, 0), (12, 0), (12, 8), (0, 8)]
    for i in range(4):
        a, b = rect[i], rect[(i + 1) % 4]
        msp.add_line(a, b, dxfattribs={"layer": "WALLS"})
        # خط موازي لتمثيل سمك الحائط
        off = (t, t) if a[0] == b[0] else (0, t)
        if a[1] == 8: off = (0, -t)
        if a[0] == 12: off = (-t, 0)
        msp.add_line((a[0] + off[0], a[1] + off[1]), (b[0] + off[0], b[1] + off[1]),
                     dxfattribs={"layer": "WALLS"})

    # حوائط داخلية: فاصل عند x=6 وفاصل عند y=4 (جزئيًا)
    msp.add_line((6, 0), (6, 8), dxfattribs={"layer": "WALLS"})
    msp.add_line((0, 4), (6, 4), dxfattribs={"layer": "WALLS"})
    msp.add_line((6, 4), (12, 4), dxfattribs={"layer": "WALLS"})

    # محاور
    for x in (0, 6, 12):
        msp.add_line((x, -1), (x, 9), dxfattribs={"layer": "GRID"})
    for y in (0, 4, 8):
        msp.add_line((-1, y), (13, y), dxfattribs={"layer": "GRID"})

    # أعمدة 0.3×0.6 عند التقاطعات
    blk = doc.blocks.new("COLUMN")
    blk.add_lwpolyline([(0, 0), (0.3, 0), (0.3, 0.6), (0, 0.6)], close=True)
    for x in (0, 6, 11.7):
        for y in (0, 3.7, 7.4):
            msp.add_blockref("COLUMN", (x, y), dxfattribs={"layer": "COLUMNS"})

    # أبواب ونوافذ (كائنات خطية بسيطة على طبقاتها)
    for (x, y) in [(2, 0), (8, 0), (6, 2), (3, 4)]:
        msp.add_line((x, y), (x + 0.9, y), dxfattribs={"layer": "DOORS"})
    for (x, y) in [(4, 8), (9, 8), (0, 5)]:
        msp.add_line((x, y), (x, y + 1.5) if x == 0 else (x + 1.5, y),
                     dxfattribs={"layer": "WINDOWS"})

    # تسميات الغرف
    for txt, pos in [("غرفة معيشة", (1.5, 5.5)), ("مطبخ", (8, 5.5)),
                     ("غرفة نوم", (1.5, 1.5)), ("حمام", (8, 1.5))]:
        msp.add_text(txt, dxfattribs={"layer": "TEXT", "height": 0.35}).set_placement(
            pos, align=TextEntityAlignment.MIDDLE_CENTER)

    doc.saveas(path)
    return path


if __name__ == "__main__":
    print(make_demo())
