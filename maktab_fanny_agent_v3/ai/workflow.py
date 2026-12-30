"""Bounded read-only evidence graph with durable checkpoints and trace metadata."""

import json
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

from ai.models import estimate, rerank
from ai.registry import invoke, ARGS
from monitoring.store import connect, prompts, version
from rag.index import field, EMPTY

pool = ThreadPoolExecutor(max_workers=2)
running = {}
lock = Lock()


def save(state):
    now = time.time()
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        if any(
            not db.execute(
                "SELECT 1 FROM chunks WHERE id=? AND project=?",
                (h["id"], state["project"]),
            ).fetchone()
            for h in state["sources"]
        ):
            state.update(
                sources=[],
                answer=EMPTY,
                status="error",
                error="تغيّرت المصادر. أعد البحث.",
            )
        db.execute(
            "INSERT OR REPLACE INTO runs VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (
                state["trace_id"],
                state["project"],
                state["agent"],
                state["started"],
                int((now - state["started"]) * 1000),
                state["status"],
                state["version"],
                state["hash"],
                json.dumps(state["steps"], ensure_ascii=False),
                state["tokens"],
                len(state["sources"]),
            ),
        )
        db.execute(
            "INSERT OR REPLACE INTO settings VALUES(?,?)",
            ("job:" + state["trace_id"], json.dumps(state, ensure_ascii=False)),
        )


def read(trace_id):
    with connect() as db:
        row = db.execute(
            "SELECT value FROM settings WHERE name=?", ("job:" + trace_id,)
        ).fetchone()
    if not row:
        raise ValueError("مهمة غير موجودة")
    state = json.loads(row[0])
    if state["status"] in ("running", "queued") and trace_id not in running:
        state["status"] = "stopped"
    return state


def submit(data, resume=False):
    if resume:
        s = read(data["trace_id"])
        if s["status"] == "done":
            return s
        if "rerank" in s["plan"] and data.get("approve_rerank") is not True:
            raise ValueError("يلزم تأكيد إعادة الترتيب عند الاستكمال")
        s.pop("error", None)
        s["limit"] = 5
    else:
        args = {k: field(data, k, k in ("project", "query")) for k in ARGS}
        with connect() as db:
            v = version(db)
        plan = ["lookup", "hybrid", "verify"]
        if data.get("approve_rerank") is True:
            plan.insert(2, "rerank")
        s = dict(
            trace_id=uuid.uuid4().hex,
            project=args["project"],
            agent="surveyor",
            started=time.time(),
            version=v,
            hash=prompts()[v],
            args=args,
            plan=plan,
            steps=[],
            sources=[],
            tokens=estimate(args["query"]),
            limit=max(1, min(5, int(data.get("limit", 5)))),
            cost=None,
        )
    with lock:
        if s["trace_id"] in running or len(running) >= 12:
            raise ValueError("انتظر انتهاء المهام الحالية")
        s["status"] = "queued"
        save(s)
        running[s["trace_id"]] = True
        pool.submit(execute, s)
    return {"trace_id": s["trace_id"], "plan": list(s["plan"])}


def cancel(trace_id):
    with lock:
        if trace_id in running:
            running[trace_id] = False


def execute(s):
    tid = s["trace_id"]
    node = "start"
    try:
        while len(s["steps"]) < len(s["plan"]):
            if not running[tid] or len(s["steps"]) >= s["limit"] or s["tokens"] > 6000:
                s["status"] = "stopped"
                return
            node = s["plan"][len(s["steps"])]
            s["status"] = "running"
            save(s)
            if s["status"] == "error":
                return
            start = time.monotonic()
            if node in ("lookup", "hybrid"):
                observation = invoke(s["agent"], node, s["args"])
                if "error" in observation:
                    raise ValueError(observation["error"])
                s["sources"] = observation["result"]
                if node == "lookup" and len(s["sources"]) == 5:
                    s["plan"].remove("hybrid")
                if not s["sources"] and node == "hybrid" and "rerank" in s["plan"]:
                    s["plan"].remove("rerank")
            elif node == "rerank":
                s["sources"] = rerank(s["args"]["query"], s["sources"], s["version"])
            else:
                check = invoke("reviewer", "hybrid", s["args"])
                if "error" in check:
                    raise ValueError(check["error"])
                valid = {h["id"]: h for h in check["result"]}
                s["sources"] = [
                    h
                    for h in s["sources"]
                    if h["id"] in valid and h["digest"] == valid[h["id"]]["digest"]
                ]
                s["answer"] = (
                    "\n".join(
                        f"{h['text']} [{h['citation']}]" for h in s["sources"][:3]
                    )
                    or EMPTY
                )
                s["review"] = (
                    "راجع اختلاف القيم بين المصادر قبل الاعتماد"
                    if len(s["sources"]) > 1
                    else ""
                )
            s["steps"].append(
                dict(
                    node=node,
                    hits=len(s["sources"]),
                    ms=round((time.monotonic() - start) * 1000),
                )
            )
            s["tokens"] = estimate(
                s["args"]["query"] + "".join(h["text"] for h in s["sources"])
            )
        s["status"] = "done" if running[tid] else "stopped"
    except Exception:
        s["status"] = "error"
        s["error"] = "تعذرت خطوة " + node + "، راجع الإعدادات أو أعد البحث محليًا"
    finally:
        with lock:
            try:
                save(s)
            finally:
                running.pop(tid, None)


def chat_lookup(body, emit):
    """Local-only chat shortcut. Keep retrieved documents out of provider history."""
    project, sep, question = body.partition("|")
    if not sep:
        raise ValueError("استخدم /rag اسم المشروع | السؤال")
    job = submit({"project": project.strip(), "query": question.strip()})
    emit("system", "system", "خطة البحث المحلي · " + " ← ".join(job["plan"]))

    def finish():
        for _ in range(600):
            result = read(job["trace_id"])
            if result["status"] not in ("queued", "running"):
                emit(
                    "system",
                    "system",
                    result.get("answer") or result.get("error") or "توقف البحث",
                )
                return
            time.sleep(0.1)
        emit("system", "system", "راجع لوحة مراقبة المهام")

    from threading import Thread

    Thread(target=finish, daemon=True).start()
    return job
