"""Project export records onto a replay timeline in manifest order."""


def manifest_scene(plan):
    elements = []
    for el in plan["elements"]:
        g, dims = el["geometry"], el["dimensions"]
        if "x1" in g:
            pts = [[g["x1"], g["y1"]], [g["x2"], g["y2"]]]
            if pts[0] == pts[1]:
                pts.pop()
        elif "x" in g:
            pts = [[g["x"], g["y"]]]
        else:
            raise ValueError("عنصر دون إحداثيات " + el["id"])
        z = dims.get("sill", 0)
        height = dims.get("height", el.get("height", 0))
        if dims.get("role") == "long":
            height = plan["wall_height"]
        elements.append(
            dict(
                el,
                kind=el["type"],
                pts=pts,
                label=el["name"],
                z0=z,
                z1=z + height,
                thick=dims.get("thickness", 0.025 if el["type"] == "rebar" else 0.16),
            )
        )
    return dict(
        ok=True,
        source="manifest",
        title=plan["source"],
        floor=str(len(elements)) + " عنصر وبند",
        extents=plan["extents"],
        elements=elements,
        counts=plan["counts"],
        insunits=plan["insunits"],
    )
