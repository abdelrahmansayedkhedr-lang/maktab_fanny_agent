"""Real bridge identity, failure and conflict checks with isolated storage."""

from pathlib import Path
import sys, time, tempfile, threading
from http.server import ThreadingHTTPServer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import team, providers, quantity_service as qs
import webapp


def wait():
    for _ in range(300):
        r = team.snapshot()
        if r["state"] != "running":
            return r
        time.sleep(0.02)
    raise AssertionError("timeout")


with tempfile.TemporaryDirectory() as tmp:
    webapp.workspace.ROOT = Path(tmp)
    providers.ASSIGN_PATH = str(Path(tmp) / "assign")
    server = ThreadingHTTPServer(("127.0.0.1", 0), qs.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    assign = {
        r: dict(webhook_url=f"http://127.0.0.1:{server.server_port}/estimate")
        for r in team.ROLES
    }
    providers.save_assignments(dict(agents=assign))
    try:
        team.configure(dict(team.DEFAULT, rounds=4), team.ROLES)
        raise AssertionError
    except ValueError:
        pass
    path = str(Path(__file__).resolve().parents[1] / "demo_plan.dxf")
    plan = webapp.Handler._current_plan(None, path)
    plan["counts"]["column"] += 1
    uid = team.start(
        "حصر وتسعير اللوحة",
        "boq",
        path,
        plan,
        webapp.default_roster(),
        webapp.emit,
        webapp.deliver,
    )
    run = wait()
    assert run["state"] == "conflict" and run["round"] == 3
    team.resolve(uid, "revise", path, webapp.WRITES)
    assert team.snapshot()["state"] == "cancelled"
    team.configure(
        dict(team.DEFAULT, automatic=False, manual={"survey": "walls"}, rounds=1),
        team.ROLES,
    )
    plan["counts"]["column"] -= 1
    team.start(
        "حصر وتسعير اللوحة",
        "boq",
        path,
        plan,
        webapp.default_roster(),
        webapp.emit,
        webapp.deliver,
    )
    run = wait()
    assert (
        run["round"] == 1
        and next(t for t in run["tasks"] if t["role"] == "survey")["owner"] == "walls"
    )
    assert not webapp.STATE["last_outputs"]
    for response in ("", '{"proposal":123}', '{"agent":"manager"}'):
        try:
            team.validate(response, {}, "boq")
            raise AssertionError
        except ValueError:
            pass
    team.TIMEOUT = 0.2
    from core import bridge

    key = bridge.create_pairing("muse", "Muse")
    bridge.poll_inbox(key)
    thread = threading.Thread(target=team.bridge_call, args=("muse", {"text": "test"}))
    thread.start()
    for _ in range(60):
        if team.inbox("muse"):
            break
        time.sleep(0.002)
    task = team.inbox("muse")[0]["taskId"]
    assert not team.inbox("cue") and not team.answer("cue", task, "x")
    assert team.answer("muse", task, {"value": 2})
    thread.join()
    assert not team.answer("muse", task, "x")
    try:
        team.bridge_call("muse", dict(text="timeout"))
        raise AssertionError
    except TimeoutError:
        pass
    assert not team.inbox("muse")
    server.shutdown()
    print(
        "Bounded conflict, manual assignment, invalid responses, bridge isolation and timeout passed"
    )
