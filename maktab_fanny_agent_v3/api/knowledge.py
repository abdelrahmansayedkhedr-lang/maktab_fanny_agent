"""HTTP contract for the local knowledge workspace. No agent bearer access."""

import json
from ai import workflow
from ai.registry import discover, invoke
from core.providers import load_env
from monitoring.store import connect, prompts, version
from rag.index import field, library


def dispatch(action, data):
    project = field(data, "project", True)
    if action in ("index", "remove", "list"):
        return {"files": library(data, action)}
    if action == "ask":
        return workflow.submit(data)
    if action in ("poll", "cancel", "resume"):
        tid = field(data, "trace_id", True)
        state = workflow.read(tid)
        if state["project"] != project:
            raise ValueError("مهمة غير موجودة")
        if action == "cancel":
            workflow.cancel(tid)
        if action == "resume":
            return workflow.submit(data, True)
        return state
    if action == "discover":
        return {"tools": list(discover("reviewer"))}
    if action == "tool":
        return invoke(
            "reviewer", data["name"], {**data["arguments"], "project": project}
        )
    if action in ("monitor", "rollback"):
        with connect() as db:
            versions = prompts()
            if action == "rollback":
                v = field(data, "version", True)
                if v not in versions:
                    raise ValueError("إصدار غير معروف")
                db.execute("INSERT OR REPLACE INTO settings VALUES('version',?)", (v,))
            rows = [
                dict(r)
                for r in db.execute(
                    "SELECT * FROM runs WHERE project=? ORDER BY started DESC LIMIT 20",
                    (project,),
                )
            ]
            for row in rows:
                row["steps"] = json.loads(row["steps"])
                if (
                    row["status"] in ("running", "queued")
                    and row["trace_id"] not in workflow.running
                ):
                    row["status"] = "stopped"
            return dict(
                version=version(db),
                versions=versions,
                runs=rows,
                calls=[
                    dict(r)
                    for r in db.execute(
                        "SELECT * FROM tool_runs WHERE project=? ORDER BY started DESC LIMIT 100",
                        (project,),
                    )
                ],
                rerank=bool(load_env().get("ERTH_RERANK_PROVIDER")),
                cost=None,
            )
    raise ValueError("مسار غير معروف")
