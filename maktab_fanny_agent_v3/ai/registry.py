"""Read-only tools shared by local planning and MCP stdio."""

import json
from rag.index import search, library

ARGS = {
    k: {"type": "string", "maxLength": 140}
    for k in ("project", "discipline", "level", "kind", "date", "query")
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


def discover(role):
    for name in GRANTS.get(role, ()):
        yield dict(
            name=name,
            description=TOOLS[name][0],
            inputSchema={
                "type": "object",
                "properties": ARGS,
                "additionalProperties": False,
                "required": ["project"] if name == "sources" else ["project", "query"],
            },
        )


def invoke(role, name, args):
    if name not in GRANTS.get(role, ()):
        return {"error": "الأداة غير مصرّح بها"}
    if not isinstance(args, dict) or any(
        k not in ARGS or not isinstance(v, str) or len(v) > 140 for k, v in args.items()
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

    for line in sys.stdin:
        try:
            response = rpc(json.loads(line))
        except (ValueError, TypeError, AttributeError):
            response = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32600, "message": "Invalid request"},
            }
        if response:
            print(json.dumps(response), flush=True)
