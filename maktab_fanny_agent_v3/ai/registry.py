"""Local planning and MCP stdio. Engineering tools require an explicit drawing."""

import json
import uuid
import time
from monitoring.store import connect
from rag.index import search, library
from ai.guard import clean

ARGS = {
    k: {"type": "string", "maxLength": 140}
    for k in (
        "project",
        "discipline",
        "level",
        "kind",
        "date",
        "query",
        "layer",
        "element",
    )
}
TOOLS = {
    "sources": ("مصادر المشروع", lambda d: library(d, "list")),
    "lookup": ("بحث حرفي موثق", lambda d: search(d, False)),
    "hybrid": ("بحث عربي وإنجليزي", search),
}
GRANTS = {
    "surveyor": ("sources", "lookup", "hybrid"),
    "reviewer": ("sources", "hybrid"),
    "reader": ("sources",),
}


SCHEMAS = {
    name: dict(
        type="object",
        properties=ARGS,
        additionalProperties=False,
        required=["project"] if name == "sources" else ["project", "query"],
    )
    for name in TOOLS
}


def discover(role):
    for name in GRANTS.get(role, ()):
        yield dict(
            name=name,
            description=TOOLS[name][0],
            inputSchema=SCHEMAS[name],
        )


def invoke(role, name, args):
    tid = uuid.uuid4().hex
    start = time.time()
    result = _call(role, name, args)
    project = args.get("project", "") if isinstance(args, dict) else ""
    with connect() as db:
        db.execute(
            "INSERT INTO tool_runs VALUES(?,?,?,?,?,?)",
            (
                tid,
                clean(project) if isinstance(project, str) and len(project) <= 140 else "",
                name if isinstance(name, str) and name in TOOLS else "unknown",
                start,
                round((time.time() - start) * 1000),
                result.get("error", ""),
            ),
        )
    return {**result, "trace_id": tid}


def _call(role, name, args):
    if name not in GRANTS.get(role, ()):
        return {"error": "الأداة غير مصرّح بها"}
    schema = SCHEMAS[name]
    if (
        not isinstance(args, dict)
        or not all(k in args for k in schema["required"])
        or any(
            k not in schema["properties"]
            or not isinstance(v, str)
            or len(v) > 140
            or v not in schema["properties"][k].get("enum", [v])
            for k, v in args.items()
        )
    ):
        return {"error": "راجع بنية المدخلات"}
    try:
        return {"result": TOOLS[name][1](args)}
    except Exception:
        return {"error": "تعذر تنفيذ الأداة. تحقق من المشروع والسؤال والفلاتر."}


def rpc(msg, role="reviewer"):
    method = msg.get("method")
    out = {"jsonrpc": "2.0", "id": msg.get("id")}
    if "id" not in msg:
        return
    if method == "initialize":
        out["result"] = {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "erth", "version": "1.0"},
        }
    elif method == "ping":
        out["result"] = {}
    elif method == "tools/list":
        out["result"] = {"tools": list(discover(role))}
    elif method == "tools/call":
        p = msg.get("params", {})
        value = invoke(role, p.get("name"), p.get("arguments", {}))
        out["result"] = {
            "isError": "error" in value,
            "content": [
                {"type": "text", "text": json.dumps(value, ensure_ascii=False)}
            ],
        }
    else:
        out["error"] = {"code": -32601, "message": "Method not found"}
    return out


if __name__ == "__main__":
    import sys

    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--drawing")
    drawing = parser.parse_args().drawing
    role = "reviewer"
    if drawing:
        from ai.engineering import enable

        enable(drawing, TOOLS, GRANTS, SCHEMAS)
        role = "engineering"
    for line in sys.stdin:
        try:
            response = rpc(json.loads(line), role)
        except (ValueError, TypeError, AttributeError):
            response = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32600, "message": "Invalid request"},
            }
        if response:
            print(json.dumps(response), flush=True)
