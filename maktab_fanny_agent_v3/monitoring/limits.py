"""Rolling estimated input budget per model provider, persisted across restarts."""

import time
from monitoring.store import connect


def reserve(pid, tokens, settings):
    minute = int(settings.get(pid + "_RPM", 10))
    budget = int(settings.get(pid + "_DAILY_INPUT", 100000))
    now = time.time()
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute(
            "CREATE TABLE IF NOT EXISTS calls(pid TEXT, ts REAL, tokens INTEGER)"
        )
        db.execute("DELETE FROM calls WHERE ts<?", (now - 86400,))
        count, total = db.execute(
            "SELECT count(CASE WHEN ts>? THEN 1 END),coalesce(sum(tokens),0) FROM calls WHERE pid=?",
            (now - 60, pid),
        ).fetchone()
        if count >= minute:
            raise ValueError("بلغت سقف طلبات المزود. انتظر دقيقة.")
        if total + tokens > budget:
            raise ValueError("تم إيقاف الاستدعاء لتجاوز ميزانية الإدخال اليومية")
        db.execute("INSERT INTO calls VALUES(?,?,?)", (pid, now, tokens))
