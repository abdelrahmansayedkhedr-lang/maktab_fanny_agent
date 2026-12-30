"""Yield a stable, human-readable reference and text. Never execute file content."""

import io
import json
import re
import zipfile
from pathlib import Path

from ai.guard import safe_chunk


def rows(values):
    return " | ".join(str(x) if x is not None else "" for x in values)


def records(elements):
    for e in elements:
        layer, eid, level = (str(e.get(k, "")) for k in ("layer", "id", "level"))
        if not eid:
            raise ValueError("عنصر بلا رقم")
        dims = e.get("dimensions", {})
        text = rows(
            [e.get(k) for k in ("name", "type", "material", "host_id")]
            + [
                "طول" if "length" in dims else "",
                "تسليح قطر" if "diameter_mm" in dims else "",
                json.dumps(dims, ensure_ascii=False),
            ]
        )
        yield f"لوحة Model · {layer} · {eid} · {level}", text, (layer, eid, level)


def sections(name, raw):
    ext = Path(name).suffix.lower()
    if ext in (".docx", ".xlsx"):
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            if sum(i.file_size for i in z.infolist()) > 48_000_000:
                raise ValueError("الملف المضغوط كبير جدًا")
    if ext == ".pdf":
        from pypdf import PdfReader

        for n, page in enumerate(PdfReader(io.BytesIO(raw)).pages, 1):
            yield f"صفحة {n}", page.extract_text() or ""
    elif ext == ".docx":
        from docx import Document

        doc = Document(io.BytesIO(raw))
        title = ""
        for n, p in enumerate(doc.paragraphs, 1):
            if p.style and p.style.name.startswith("Heading"):
                title = p.text[:120]
            yield f"{title} · فقرة {n}", p.text
        for i, table in enumerate(doc.tables, 1):
            header = rows(c.text for c in table.rows[0].cells)
            for j, row in enumerate(table.rows[1:], 2):
                yield (
                    f"جدول {i} صف {j}",
                    header + "\n" + rows(c.text for c in row.cells),
                )
    elif ext == ".xlsx":
        from openpyxl import load_workbook

        book = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
        try:
            for sheet in book:
                if sheet.sheet_state != "visible":
                    continue
                it = iter(sheet.values)
                head = rows(next(it, ()))
                for n, row in enumerate(it, 2):
                    if any(v is not None for v in row):
                        yield f"{sheet.title} · صف {n}", head + "\n" + rows(row)
        finally:
            book.close()
    elif ext == ".json":
        yield from records(json.loads(raw)["elements"])
    elif ext in (".dxf", ".dwg"):
        import ezdxf
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as td:
            path = Path(td) / ("drawing" + ext)
            path.write_bytes(raw)
            if ext == ".dwg":
                from core.dwg_convert import convert_dwg_to_dxf

                path = Path(convert_dwg_to_dxf(str(path), str(Path(td) / "converted")))
            doc = ezdxf.readfile(path)
            from core.element_plan import build_element_plan
            from core.boq import load_config

            cfg = load_config(str(Path(__file__).resolve().parents[1] / "config.json"))
            yield from records(build_element_plan(str(path), cfg)["elements"])
            for layout in doc.layouts:
                for e in layout.query("TEXT MTEXT INSERT"):
                    text = (
                        rows(a.dxf.text for a in e.attribs)
                        if e.dxftype() == "INSERT"
                        else e.plain_text()
                    )
                    if text.strip():
                        yield (
                            f"لوحة {layout.name} · {e.dxf.layer} #{e.dxf.handle}",
                            text,
                            (e.dxf.layer, e.dxf.handle, ""),
                        )
    elif ext in (".txt", ".md", ".csv"):
        title = ""
        lines = raw.decode("utf-8-sig").splitlines()
        for n, line in enumerate(lines, 1):
            if re.match(r"^(#|بند|لوحة|section\b|\d+[.)])", line, re.I):
                title = line[:100]
            yield (
                f"سطر {n} {title if line != title else ''}".strip(),
                (lines[0] + "\n" if ext == ".csv" and n > 1 else "") + line,
            )
    else:
        raise ValueError("استخدم PDF نصيًا أو DOCX أو XLSX أو DXF أو TXT أو CSV أو MD")


def chunks(name, raw):
    count = size = 0
    for ref, text, *tags in sections(name, raw):
        meta = tuple(safe_chunk(t)[:140] for t in tags[0]) if tags else ("", "", "")
        text = safe_chunk(text)
        if not text:
            continue
        for start in range(0, len(text), 800):
            count += 1
            size += len(text[start : start + 900])
            if count > 20000 or size > 6000000:
                raise ValueError("قسّم الملف إلى أجزاء أصغر")
            yield safe_chunk(ref), text[start : start + 900], meta
            if start + 900 >= len(text):
                break
