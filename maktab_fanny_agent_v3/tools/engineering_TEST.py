"""[TEST-MOCK] Only the Autodesk HTTP endpoint is simulated here."""

from pathlib import Path
from tempfile import TemporaryDirectory
import sys, threading, json, subprocess

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from tools.mock_asd_server_TEST import create_mock_asd_server
from core import asd_bridge, workspace_bridge as bridge
from core.element_plan import build_element_plan
from core.group_modes import pick_agents
from core.auth import request_email_login, verify_magic_token
from core import auth
from urllib.parse import urlparse, parse_qs

with TemporaryDirectory() as temp:
    bridge.ROOT = Path(temp)
    auth.SESSIONS_FILE = str(Path(temp) / "sessions.json")
    auth._load_env_map = lambda: {}

    def magic():
        link = request_email_login("local@example.test", "http://localhost")[
            "magic_link"
        ]
        return parse_qs(urlparse(link).query)["token"][0]

    old, new = magic(), magic()
    assert not verify_magic_token(old)["ok"]
    assert verify_magic_token(new)["ok"] and not verify_magic_token(new)["ok"]
    a = dict(id="test", label="Test")
    key = bridge.manage("issue", a, "")["key"]

    def inbox():
        return bridge.request("GET", "inbox", "Bearer " + key, {}, {})[0]

    assert not bridge.profiles()["test"]["connected"]
    for _ in range(120):
        assert inbox() == 200
    assert inbox() == 429
    assert bridge.request("GET", "inbox", "Bearer wrong", {}, {})[0] == 401
    bridge.manage("revoke", a, "")
    assert inbox() == 401
    names = [str(i) for i in range(55)]
    assert len(pick_agents("", "sequential", names, names)) == 50
    print("Magic replacement, revoke, rate and sequential caps OK")

    with create_mock_asd_server(0) as server:
        asd_bridge.ASD_BRIDGE_URL = "http://127.0.0.1:" + str(server.server_port)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        result = asd_bridge.send_plan_to_asd(
            build_element_plan(str(root / "demo_plan.dxf"))
        )
        assert len(result["results"]) == 65 and result["mock"]
        print("ASD TEST-MOCK structural IDs", len(result["results"]))
        server.shutdown()

    requests = [dict(id=1, method="tools/list")]
    for name, args in [
        ("quantities", {}),
        ("export", {"format": "model"}),
        ("export", {"format": "unknown"}),
        ("platform", {}),
        ("bridge", {}),
    ]:
        requests.append(
            dict(
                id=len(requests) + 1,
                method="tools/call",
                params=dict(name=name, arguments=args),
            )
        )
    r = subprocess.run(
        [sys.executable, "-m", "ai.registry", "--drawing", "demo_plan.dxf"],
        cwd=root,
        input="".join(json.dumps(q) + "\n" for q in requests),
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    )
    out = [json.loads(s)["result"] for s in r.stdout.splitlines()]
    assert len(out[0]["tools"]) == 4 and out[3]["isError"]
    qty, export, error, platform, profiles = [
        json.loads(m["content"][0]["text"]) for m in out[1:]
    ]
    assert (
        qty["result"]["total"] == 469732.4
        and (root / export["result"]["file"]).is_file()
    )
    assert len({x["trace_id"] for x in [qty, export, error, platform, profiles]}) == 5
    print(
        "MCP",
        qty["result"]["total"],
        export["result"]["counts"],
        platform["result"]["platform"],
    )
