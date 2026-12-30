"""Optional local HTTP estimating provider. Numerical results only, no language model."""

import json
import threading
import math
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def calculate(data):
    task = data["task"]
    role = task["role"]
    x = data["evidence"]
    if not x.get("rows") or x["scope"] != "boq":
        raise ValueError("يختص هذا المزود بحصر وتسعير اللوحات")
    c = x["counts"]
    cfg = x["cfg"]
    walls = x["walls"]
    length = sum(math.dist(a, b) for a, b in walls)
    gross = length * cfg["wall_height"]
    doors = c.get("door", 0) * cfg["door_area"]
    windows = c.get("window", 0) * cfg["window_area"]
    net = max(0, gross - doors - windows)
    xs = [p[0] for line in walls for p in line]
    ys = [p[1] for line in walls for p in line]
    area = (max(xs) - min(xs)) * (max(ys) - min(ys)) if xs else 0
    concrete = (
        math.prod(cfg["column_section"]) * cfg["wall_height"] * c.get("column", 0)
    )
    qty = [net, net * cfg["paint_sides"], concrete, area, c.get("door", 0), windows]
    rows = x["rows"]
    costs = [
        Decimal(str(round(q, 2))) * Decimal(str(row[3]))
        for q, row in zip(qty, rows, strict=True)
    ]
    total = round(float(sum(costs)), 2)
    upper = round(
        total + (gross - net) * (rows[0][3] + cfg["paint_sides"] * rows[1][3]), 2
    )
    diffs = {
        row[0]: round(q - row[1], 3)
        for q, row in zip(qty, rows)
        if abs(q - row[1]) > 0.005
    }
    selected = {
        "axes": {
            "محاور": c.get("grid", 0),
            "عرض الغلاف": max(xs) - min(xs) if xs else 0,
            "عمق الغلاف": max(ys) - min(ys) if ys else 0,
        },
        "walls": {
            "طول م": length,
            "إجمالي م²": gross,
            "صافي م²": net,
            "دهان م²": qty[1],
        },
        "structure": {"أعمدة": c.get("column", 0), "خرسانة م³": concrete},
        "stairs": {"مقاطع سلم": c.get("stair", 0)},
        "openings": {"خصم أبواب م²": doors, "خصم زجاج م²": windows},
        "floors": {
            "حدود السقف التقديرية م²": area,
            "خرسانة تقديرية م³": area * cfg["slab_thickness"],
        },
        "survey": {row[0]: q for row, q in zip(rows, qty)},
        "pricing": {row[0] + " ج.م": float(cost) for row, cost in zip(rows, costs)},
        "review": {
            "فروق بنود": len(diffs),
            "فرق إعادة الجمع": total - x["total"],
            "زيادة قبل الخصم": upper - total,
        },
        "report": {"بنود": len(rows), "عناصر": sum(c.values()), "قيمة البنود": total},
    }[role]
    peers = data["peers"]
    critiques = {
        k: round(float(v["total"]) - total, 2)
        for k, v in peers.items()
        if v.get("total") is not None
    }
    openings_checked = any(
        k == "openings"
        and isinstance(v.get("proposal"), dict)
        and all(
            type(v["proposal"].get(label)) in (float, int)
            and abs(v["proposal"][label] - expected) < 0.005
            for label, expected in (("خصم أبواب م²", doors), ("خصم زجاج م²", windows))
        )
        for k, v in peers.items()
    )
    basis = (
        "gross" if role == "walls" and not openings_checked and upper > total else "net"
    )
    # The gross alternative is an upper bound for budgeting, never a certified bill.
    rate_risk = {r[0]: r[3] for r in rows if r[3] <= 0 and r[1] > 0}
    return dict(
        proposal={k: round(v, 3) for k, v in selected.items()},
        basis=basis,
        total=upper if basis == "gross" else total,
        alternative=total if basis == "gross" else upper,
        risk={
            "أسعار غائبة": rate_risk,
            "فروق القياس": diffs,
            "مساحة تقديرية من الغلاف": area,
        },
        benefit={"فرق خصم الفتحات ج.م": round(upper - total, 2)},
        critique=critiques,
        conflict=bool(diffs or rate_risk or not walls or gross < doors + windows),
    )


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            size = int(self.headers["Content-Length"])
            if self.path != "/estimate" or not 0 < size <= 8000000:
                raise ValueError
            payload = json.loads(self.rfile.read(size))
            result = calculate(payload)
            raw = json.dumps(result, ensure_ascii=False, allow_nan=False).encode()
        except (KeyError, TypeError, ValueError, ArithmeticError):
            return self.send_error(422)
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


_server = None
_lock = threading.Lock()


def endpoint():
    """Start only when explicitly selected in the local provider matrix."""
    global _server
    with _lock:
        if _server is None:
            _server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
            threading.Thread(target=_server.serve_forever, daemon=True).start()
        return f"http://127.0.0.1:{_server.server_port}/estimate"


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8778), Handler).serve_forever()
