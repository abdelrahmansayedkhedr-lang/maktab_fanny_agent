"""Local bilingual sparse embeddings, BM25 and reciprocal rank fusion."""

import base64
import hashlib
import json
import math
import re
import unicodedata
from collections import Counter
from datetime import date
from pathlib import Path

from ai.guard import clean
from monitoring.store import connect
from rag.loaders import chunks
from core.dwg_convert import DwgConvertError

FIELDS = ("discipline", "level", "date", "kind")
KINDS = ("spec", "quantity", "price", "rebar")
EMPTY = "لا توجد معلومة موثقة لهذا السؤال في المصادر المحددة."
ALIASES = {
    "concrete": "خرسانة خرسانه concrete",
    "strength": "مقاومة مقاومه strength grade",
    "column": "عمود اعمدة اعمده column columns",
    "wall": "حائط حوائط جدار جدران walls wall",
    "first": "اول first",
    "ground": "ارضي ground",
    "floor": "دور طابق مستوى floor level",
    "slab": "بلاطة بلاطه بلاطات slab slabs",
    "rebar": "حديد تسليح rebar reinforcement",
    "diameter": "قطر اقطار diameter",
    "cover": "غطاء cover",
    "price": "سعر اسعار تكلفه تكلفة pricing price cost prices",
    "quantity": "كميه كمية كميات حصر boq quantity quantities",
    "length": "طول اطوال length",
    "thickness": "سمك سماكه thickness",
    "spec": "مواصفات مواصفه specification specifications spec",
    "cement": "اسمنت cement",
    "beam": "كمرات كمره beam beams",
    "steel": "فولاذ steel",
}
STOP = set(
    "ما ماهي هو هي كم من في علي عن هل و ما هو اريد حسب ضمن متى متي لي the is what of for in how much a an and to are".split()
)


def words(text):
    text = unicodedata.normalize("NFKC", text.lower()).translate(
        str.maketrans("أإآىة٠١٢٣٤٥٦٧٨٩", "ااايه0123456789")
    )
    text = re.sub("[ـً-ْ]", "", text)
    for w in re.findall(r"[a-z]+[0-9]*|[0-9]+(?:[.]\d+)?|[ء-ي]+", text):
        if w.startswith("للا"):
            w = "ا" + w[3:]
        w = re.sub("^لل(?=.{3})|^ال(?=.{3})", "", w)
        if w not in STOP:
            yield w


LEXICON = {w: k for k, group in ALIASES.items() for w in words(group)}


def concepts(text):
    return [LEXICON.get(w, w) for w in words(text)]


def vector(text):
    counts = Counter()
    for token in concepts(text):
        counts[token] += 3
        for i in range(len(token) - 2):
            counts["#" + token[i : i + 3]] += 1
    norm = math.sqrt(sum(x * x for x in counts.values())) or 1
    return {k: round(v / norm, 6) for k, v in counts.items()}


def field(data, k, required=False):
    value = data.get(k, "")
    if (
        not isinstance(value, str)
        or len(value) > 140
        or (required and not value.strip())
    ):
        raise ValueError("حقل غير صالح: " + k)
    value = value.strip()
    if value and k == "date":
        value = date.fromisoformat(value).isoformat()
    if value and k == "kind" and value not in KINDS:
        raise ValueError("نوع مستند غير معروف")
    if k == "trace_id" and re.fullmatch("[0-9a-f]{32}", value):
        return value
    if value != clean(value):
        raise ValueError("احذف البيانات الحساسة من الحقول")
    return value


def library(data, action):
    project = field(data, "project", True)
    with connect() as db:
        if action in ("index", "remove"):
            name = Path(field(data, "file", True)).name
            if action == "index":
                raw = base64.b64decode(data["content"], validate=True)
                if not raw or len(raw) > 12_000_000:
                    raise ValueError("الحد 12 ميجابايت لكل مستند")
                metadata = [field(data, k) for k in FIELDS]
                metadata[-1] = metadata[-1] or "spec"
                digest = hashlib.sha256(raw).hexdigest()
                try:
                    items = [
                        (
                            project,
                            name,
                            *metadata,
                            ref,
                            text,
                            json.dumps(vector(ref + " " + text), ensure_ascii=False),
                            digest,
                            meta,
                        )
                        for ref, text, meta in chunks(name, raw)
                    ]
                except DwgConvertError as exc:
                    raise ValueError(
                        "تعذر تحويل DWG. ثبّت LibreDWG أو ODA أو ارفع DXF."
                    ) from exc
                except Exception as exc:
                    raise ValueError(
                        "تعذّرت قراءة الملف. تحقق من الصيغة والحجم والحماية."
                    ) from exc
                if not items:
                    raise ValueError("لم يُستخرج نص. استخدم OCR للصور أو ملفًا نصيًا.")
            # Expire checkpoints that refer to previous versions of this source.
            db.execute("BEGIN IMMEDIATE")
            old = db.execute(
                "SELECT 1 FROM chunks WHERE project=? AND file=?", (project, name)
            ).fetchone()
            if old:
                for run in db.execute(
                    "SELECT trace_id FROM runs WHERE project=?", (project,)
                ).fetchall():
                    key = "job:" + run["trace_id"]
                    saved = db.execute(
                        "SELECT value FROM settings WHERE name=?", (key,)
                    ).fetchone()
                    if saved and any(
                        h["file"] == name for h in json.loads(saved[0])["sources"]
                    ):
                        db.execute("DELETE FROM settings WHERE name=?", (key,))
            db.execute("DELETE FROM chunks WHERE project=? AND file=?", (project, name))
            if action == "index":
                for *values, meta in items:
                    cursor = db.execute(
                        "INSERT INTO chunks VALUES(NULL,?,?,?,?,?,?,?,?,?,?)", values
                    )
                    if any(meta):
                        db.execute(
                            "INSERT INTO drawing_meta VALUES(?,?,?,?)",
                            (cursor.lastrowid, *meta),
                        )
        return [
            dict(row)
            for row in db.execute(
                """SELECT file,discipline,level,date,kind,digest,count(*) AS count
            FROM chunks WHERE project=? GROUP BY file ORDER BY file""",
                (project,),
            )
        ]


def search(data, expand=True):
    query = field(data, "query", True)
    q = set(concepts(query) if expand else words(query))
    if not q:
        return []
    intent = next(
        (k for k in ("price", "quantity", "rebar", "spec") if k in concepts(query)),
        None,
    )
    filters = {k: field(data, k) for k in ("project", *FIELDS) if data.get(k)}
    filters["project"] = field(data, "project", True)
    for k in ("layer", "element"):
        if data.get(k):
            filters[k] = field(data, k)
    columns = {"level": "coalesce(nullif(level,''),floor) COLLATE NOCASE"}
    sql = (
        "SELECT chunks.*,layer,element,floor FROM chunks LEFT JOIN drawing_meta ON chunk=id WHERE "
        + " AND ".join(columns.get(k, k) + "=?" for k in filters)
    )
    with connect() as db:
        docs = [dict(r) for r in db.execute(sql, list(filters.values()))]
    tokens = [Counter(words(d["ref"] + " " + d["text"])) for d in docs]
    df = Counter(t for bag in tokens for t in bag)
    lexical = set(words(query))
    n = len(docs)
    avg = sum(sum(b.values()) for b in tokens) / max(1, n) or 1
    embedding = vector(query)
    for d, bag in zip(docs, tokens):
        vec = json.loads(d.pop("vector"))
        d["cosine"] = round(sum(v * vec.get(k, 0) for k, v in embedding.items()), 5)
        length = sum(bag.values())
        d["bm25"] = round(
            sum(
                math.log(1 + (n - df[w] + 0.5) / (df[w] + 0.5))
                * bag[w]
                * 2.5
                / (bag[w] + 1.5 * (0.25 + 0.75 * length / avg))
                for w in lexical
                if bag[w]
            ),
            5,
        )
        d["score"] = 0
    for metric in ("cosine", "bm25"):
        for rank, d in enumerate(sorted(docs, key=lambda x: -x[metric]), 1):
            if d[metric] > 0:
                d["score"] += 1 / (60 + rank)
    hits = []
    for d in docs:
        terms = set(
            concepts(d["ref"] + " " + d["text"])
            if expand
            else words(d["ref"] + " " + d["text"])
        )
        if not q.issubset(terms):
            continue
        d["score"] = round(d["score"] * (1.15 if d["kind"] == intent else 1), 6)
        if d["element"] and d["element"].lower() in query.lower().split():
            d["score"] = round(d["score"] * 1.3, 6)
        d["citation"] = f"{d['file']} · {d['ref']} · #{d['id']}"
        hits.append(d)
    return sorted(hits, key=lambda d: -d["score"])[:5]
