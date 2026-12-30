# -*- coding: utf-8 -*-
"""
مساحة عمل الويب المحلية — وكيل المكتب الفني (v3)
سيرفر Python stdlib فقط على 127.0.0.1 — بيفتح في متصفحك، عربي RTL سليم، خط Cairo.
كل عمل الوكلاء ظاهر خطوة بخطوة في الشات (thinking / tool / result) — مفيش شغل صامت.

التشغيل:  python webapp.py [--port 8765] [--no-browser]
"""
import argparse, json, mimetypes, os, re, sys, threading, time, urllib.parse, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

HERE = os.path.dirname(os.path.abspath(__file__))
from core import workspace_bridge as workspace, team
from ai.guard import clean
from concurrent.futures import ThreadPoolExecutor

WRITES = ThreadPoolExecutor(max_workers=1)
CHAT = ThreadPoolExecutor(max_workers=2)
SLOTS = threading.BoundedSemaphore(16)

STATIC_DIR = os.path.join(HERE, "static")
FONTS_DIR = os.path.join(HERE, "fonts")
OUT_DIR = os.path.join(HERE, "output")
UPLOAD_DIR = os.path.join(HERE, "uploads")

# ---------------- الحالة المشتركة ----------------
STATE = {
    "messages": [],          # {id, agent, to_agent, kind, text, ts, element_id, pass_num}
    "status": {},            # agent_id -> idle|working|done|error
    "seq": 0,
    "lock": threading.Lock(),
    "template": "auto",
    "last_outputs": None,    # مسارات آخر تقرير
    "metrics": {"elements": 0, "pass": 1, "errors": 0},
}


def _next_id():
    STATE["seq"] += 1
    return STATE["seq"]


def emit(agent, kind, text, to_agent=None, element_id=None, pass_num=None, tldr="", stamp=None):
    if agent not in ("user","manager","system") and kind not in ("provider","bridge"):
        agent="system"
    with STATE["lock"]:
        msg = {
            "id": _next_id(),
            "agent": agent,
            "to_agent": ("manager" if to_agent=="planner" else to_agent or ("manager" if agent=="user" else "user")),
            "kind": kind,
            "text": clean(text), "tldr": clean(tldr),
            "ts": stamp or time.strftime("%H:%M:%S"),
            "element_id": element_id or "",
            "pass_num": pass_num,
        }
        STATE["messages"].append(msg)
        if len(STATE["messages"])>2000:
            del STATE["messages"][:500]
        if kind in ("thinking", "tool"):
            STATE["status"][agent] = "working"
        if pass_num:
            STATE["metrics"]["pass"] = max(STATE["metrics"].get("pass", 1), pass_num)
        if kind == "error":
            STATE["metrics"]["errors"] = STATE["metrics"].get("errors", 0) + 1


def set_status(agent, st):
    with STATE["lock"]:
        STATE["status"][agent] = st


def _apply_assignments(roster):
    """يدمج تخصيصات المستخدم (المزود/الموديل/الويب هوك) مع قائمة الوكلاء."""
    try:
        from core.providers import load_assignments
        data = load_assignments()
        overrides = data.get("agents") or {}
        for a in roster:
            ov = overrides.get(a["id"])
            if ov:
                if ov.get("provider"):
                    a["provider"] = ov["provider"]
                if ov.get("model") is not None:
                    a["model"] = ov["model"]
                if ov.get("webhook_url") is not None:
                    a["webhook_url"] = ov["webhook_url"]
                if ov.get("role"):
                    a["role"] = ov["role"]
        for c in (data.get("custom_agents") or []):
            cat = (c.get("category") or "").lower()
            if cat not in ("cloud", "local", "api"):
                cat = "cloud" if c.get("kind") == "cloud_only" else "local"
            conn_lbl = c.get("connection_label") or (
                "سحابة — ربط مباشر هنا" if cat == "cloud"
                else ("API Key — مفتاح في .env" if cat == "api" else "على كمبيوترك — ربط محلي")
            )
            roster.append({
                "id": c["id"],
                "label": c.get("label", c["id"]),
                "code": c.get("code", c["id"][:6].upper()),
                "kind": c.get("kind", "cloud_only" if cat == "cloud" else "provider"),
                "category": cat,
                "connection_label": conn_lbl,
                "group": "custom",
                "color": c.get("color", "#0D9488"),
                "provider": c.get("provider") or "",
                "model": c.get("model", ""),
                "webhook_url": c.get("webhook_url", ""),
                "role": c.get("role", f"وكيل مخصص ({conn_lbl})"),
            })
    except Exception:
        pass
    return roster


# ---------------- الوكلاء الافتراضيون ----------------
def default_roster():
    """قائمة الوكلاء الكاملة: 12 وكيل تخصصي (طراز Building 4) + BIM + Core AI + CLI + Cloud + Custom."""
    from core.local_agents import detect_cli_agents, CLOUD_ONLY
    roster = [
        # --- النواة القيادية ---
        {"id": "planner",    "code": "LEAD",    "label": "المشرف العام",          "group": "core",  "color": "#0F172A", "kind": "provider", "provider": "", "model": "", "role": "يقود الفريق ويوزع المهام ويتابع كل تسليم"},
        {"id": "survey",     "code": "SURVEY",  "label": "حصر الكميات",           "group": "core",  "color": "#0E7C66", "kind": "tool",     "provider": None,   "model": "", "role": "حصر كميات اللوحات DXF/DWG واستخراج المقايسة"},
        {"id": "review",     "code": "REVIEW",  "label": "المراجع الهندسي",       "group": "core",  "color": "#DC2626", "kind": "provider", "provider": "", "model": "", "role": "مراجعة التعارضات وجودة الموديل (Pass 1/2/3)"},
        {"id": "pricing",    "code": "PRICING", "label": "التسعير والمقايسة",     "group": "core",  "color": "#B45309", "kind": "tool",     "provider": None,   "model": "", "role": "تسعير المقايسة وحساب التكلفة الإجمالية"},
        # --- 11+ وكيل تخصصي ---
        {"id": "walls",      "code": "WALLS",   "label": "الحوائط",               "group": "trade", "color": "#334155", "kind": "tool",     "provider": None,   "model": "", "role": "بناء الحوائط الداخلية والخارجية وحساب أطوالها"},
        {"id": "structure",  "code": "STRUCT",  "label": "الإنشائي والأعمدة",     "group": "trade", "color": "#475569", "kind": "tool",     "provider": None,   "model": "", "role": "الأعمدة والكمرات والبلاطات الإنشائية"},
        {"id": "curtain",    "code": "CURTAIN", "label": "الزجاج (Curtain)",      "group": "trade", "color": "#0284C7", "kind": "tool",     "provider": None,   "model": "", "role": "الواجهات الزجاجية والقطاعات الألمنيوم"},
        {"id": "floors",     "code": "FLOORS",  "label": "الأرضيات والغرف",       "group": "trade", "color": "#D97706", "kind": "tool",     "provider": None,   "model": "", "role": "تحديد الفراغات والبلاطات والتشطيبات الأرضية"},
        {"id": "stairs",     "code": "STAIRS",  "label": "السلالم",               "group": "trade", "color": "#2563EB", "kind": "tool",     "provider": None,   "model": "", "role": "السلالم والدرجات والدرابزين"},
        {"id": "openings",   "code": "DOORS",   "label": "الأبواب والشبابيك",     "group": "trade", "color": "#7C3AED", "kind": "tool",     "provider": None,   "model": "", "role": "توزيع الأبواب والشبابيك وأقواس الفتح"},
        {"id": "facade",     "code": "FACADE",  "label": "الواجهات",              "group": "trade", "color": "#0891B2", "kind": "provider", "provider": "", "model": "", "role": "تصميم ومراجعة الواجهات والكسوات"},
        {"id": "plumb",      "code": "PLUMB",   "label": "السباكة",               "group": "trade", "color": "#059669", "kind": "tool",     "provider": None,   "model": "", "role": "تمديدات المياه والصرف ووحدات السباكة"},
        {"id": "hvac",       "code": "HVAC",    "label": "التكييف",               "group": "trade", "color": "#EA580C", "kind": "tool",     "provider": None,   "model": "", "role": "مسارات دكت التكييف والتهوية"},
        {"id": "elec",       "code": "ELEC",    "label": "الكهرباء",              "group": "trade", "color": "#CA8A04", "kind": "tool",     "provider": None,   "model": "", "role": "وحدات الإنارة واللوحات الكهربائية"},
        {"id": "furn",       "code": "FURN",    "label": "الأثاث والفرش",         "group": "trade", "color": "#9333EA", "kind": "tool",     "provider": None,   "model": "", "role": "توزيع الأثاث وتجهيز القاعات والمكاتب"},
        # --- وكلاء برامج BIM ---
        {"id": "revit",      "code": "REVIT",   "label": "Revit (الموديل)",       "group": "bim",   "color": "#DC2626", "kind": "tool",     "provider": None,   "model": "", "role": "المشرف على الموديل الموحد داخل Revit API"},
        {"id": "cad",        "code": "CAD",     "label": "AutoCAD",               "group": "bim",   "color": "#B91C1C", "kind": "tool",     "provider": None,   "model": "", "role": "رسم الموديل في AutoCAD عبر COM API أو DXF"},
        {"id": "asd",        "code": "ASD",     "label": "ASD تسليح",             "group": "bim",   "color": "#991B1B", "kind": "tool",     "provider": None,   "model": "", "role": "تفاصيل التسليح الإنشائي في ASD"},
    ]
    from core.local_agents import CLOUD_COLORS
    for a in detect_cli_agents():
        roster.append({
            "id": a["id"], "code": a["cmd"].upper()[:6], "label": a["label"] + " (CLI)",
            "group": "cli", "color": a.get("color", "#374151"), "kind": "cli",
            "category": "local", "connection_label": a["connection_label"],
            "cmd": a["cmd"], "path": a["path"],
            "provider": None, "model": "", "installed": a["installed"],
            "role": a["note"] + ("" if a["installed"] else " — غير مثبّت على الجهاز"),
        })
    for cid, label, note in CLOUD_ONLY:
        roster.append({
            "id": cid, "code": label.replace(".", "").replace(" ", "").upper()[:6], "label": label,
            "group": "cloud", "color": CLOUD_COLORS.get(cid, "#6366F1"),
            "kind": "cloud_only", "category": "cloud",
            "connection_label": "سحابة — ربط مباشر هنا",
            "provider": None, "model": "", "role": note,
        })
    roster = [a for a in roster if a["id"] not in ("planner","curtain")]
    for aid,color in (("axes","#0D9488"),("report","#6366F1")):
        roster.insert(0,dict(id=aid,color=color,kind="provider",group="trade",code=aid.upper(),provider="",model=""))
    for a in roster:
        if a["id"] in team.ROLES:
            name,_,role,_=team.ROLES[a["id"]]
            a.update(label="وكيل "+name,role=role,kind="provider")
    roster = _apply_assignments(roster)
    roster.insert(0,dict(id="manager",label="المدير المركزي",role="إدارة المهام والقرارات",code="MANAGER",kind="system",group="core",color="#059669"))
    enrich(roster)
    return roster


def enrich(agents):
    from core.bridge import agent_status
    profiles = workspace.profiles()
    for a in agents:
        if a.get("category") in ("local", "cloud") or a["id"] in profiles:
            legacy = agent_status(a["id"]) == "connected"
            a.update(profiles.get(a["id"], {"connected": legacy, "bridge_status": "connected" if legacy else "waiting"}))


def agent_label(agent_id):
    for a in default_roster():
        if a["id"] == agent_id:
            return a["label"]
    return agent_id


# ---------------- أداة المكتب الفني (الأيدي) ----------------
def run_office_tool(file_path, emit_agent="survey", approved=None):
    """يشغّل خط الحصر الكامل على ملف DXF/DWG مع بث الخطوات للشات. يرجع ctx."""
    from core.boq import load_config
    from main import run_pipeline
    emit(emit_agent, "tool", f"بدء حصر اللوحة: {os.path.basename(file_path)}")
    cfg = load_config(os.path.join(HERE, "config.json"))
    if approved is not None:
        if STATE.get("drawing")!=file_path or team.evidence(file_path,STATE["plan"],"boq")!=approved:
            raise ValueError("تغيرت المدخلات")
    ctx = run_pipeline(file_path, output_dir(file_path), cfg)
    if approved is not None and (ctx["rows"]!=approved["rows"] or STATE.get("drawing")!=file_path):
        raise ValueError("تغيرت نتائج التسليم")
    for ln in ctx["log"]:
        emit(emit_agent, "tool", ln)
    meta = ctx["meta"]
    summary = (f"الحصر اكتمل: طول حوائط {meta['wall_len']} م، مباني صافي {dict((n, q) for n, q, u in ctx['items']).get('حوائط مباني (م2 صافي)', '?')} م2، "
               f"{meta['n_doors']} باب، {meta['n_windows']} نافذة، {meta['n_columns']} عمود. "
               f"تقدير المقايسة بأسعار الإعدادات: {ctx['total']} ج.م")
    if ctx.get("stair_items"):
        s = "؛ ".join(f"{n}: {q} {u}" for n, q, u in ctx["stair_items"])
        summary += f"\nحصر السلالم: {s}"
    emit(emit_agent, "result", summary)
    publish(file_path,word=ctx["word_path"],excel=ctx["excel_path"])
    return ctx


def deliver(drawing,data):
    return run_office_tool(drawing,approved=data)


def ask_provider(agent, text, context=""):
    from ai.models import choose, complete
    from core import providers
    if not agent.get("provider"):
        raise RuntimeError(providers.NO_PROVIDER_ERROR)
    model = choose(agent["provider"], providers.load_env())
    messages = [dict(role="user", content=part) for part in (context, text) if part]
    system = agent["label"] + " · " + agent.get("role", "")
    return complete(model, messages, system, agent.get("model") or None), model


def process_message(text, agents):
    from core.local_agents import call_webhook_agent
    for a in agents:
        aid=a["id"]
        set_status(aid,"working")
        try:
            if a.get("webhook_url"):
                reply=call_webhook_agent(a["webhook_url"],{"agent":aid,"text":text})
            elif aid in workspace.profiles():
                workspace.owner_message(text,aid)
                emit("manager","system","أُرسلت الرسالة إلى صندوق الجسر",to_agent=aid)
                set_status(aid,"waiting")
                continue
            elif a.get("provider")=="quantity_local":
                emit("manager","error","مزود حسابات فقط. استخدم أمر حصر وتسعير اللوحة",to_agent=aid)
                set_status(aid,"error")
                continue
            else:
                reply,_ = ask_provider(a,text)
            if not reply.strip(): raise ValueError
            emit(aid,"provider",reply,to_agent="user")
            set_status(aid,"done")
        except Exception as exc:
            emit("manager","error","تعذر استلام رد من المزود · "+type(exc).__name__,to_agent=aid)
            set_status(aid,"error")


def _recent_cad_files():
    active = STATE.get("drawing")
    if active and os.path.isfile(active):
        return [active]
    return []


def drawing_id(path):
    return os.path.basename(os.path.dirname(path)) if path else None


def output_dir(path):
    folder = os.path.join(OUT_DIR, drawing_id(path))
    os.makedirs(folder, exist_ok=True)
    return folder


def publish(path, **outputs):
    with STATE["lock"]:
        if STATE.get("drawing") == path:
            STATE["last_outputs"] = {**(STATE["last_outputs"] or {}), **outputs}


# ---------------- HTTP ----------------
LAN_TOKEN = None  # يُفعَّل فقط مع وضع --lan لحماية الوصول عبر الواي فاي


def _get_lan_ip():
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def _is_localhost(ip):
    return ip in ("127.0.0.1", "::1", "::ffff:127.0.0.1")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass  # كتم سجل الكونسول المزعج

    def _send(self, code, body, ctype="application/json; charset=utf-8", extra_headers=None):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "SAMEORIGIN")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Length", str(len(body)))
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False))

    def _extract_token(self):
        qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        if qs.get("t"):
            return qs["t"][0]
        if qs.get("token"):
            return qs["token"][0]
        hdr = self.headers.get("X-Access-Token")
        if hdr:
            return hdr.strip()
        cookie = self.headers.get("Cookie") or ""
        for part in cookie.split(";"):
            part = part.strip()
            if part.startswith("mf_token="):
                return part.split("=", 1)[1].strip()
        return ""

    def _check_lan_auth(self, path):
        """localhost مسموح دائمًا بدون رمز. أي عنوان LAN يحتاج رمز وصول صحيح مع --lan."""
        if not LAN_TOKEN:
            return True, False
        client_ip = self.client_address[0] if self.client_address else ""
        if _is_localhost(client_ip):
            return True, False
        # ملفات PWA العامة مسموحة لتثبيت الأيقونة
        if path in ("/manifest.webmanifest", "/sw.js") or path.startswith("/static/icon-") or path.startswith("/fonts/"):
            return True, False
        tok = self._extract_token()
        if tok and tok == LAN_TOKEN:
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            return True, bool(qs.get("token") or qs.get("t"))
        if path in ("/", "/index.html"):
            html = (
                '<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width,initial-scale=1">'
                '<title>رمز الدخول — ERTH</title>'
                '<style>body{font-family:sans-serif;background:#0F172A;color:#F8FAFC;display:flex;align-items:center;justify-content:center;min-height:100vh;margin:0;padding:16px}'
                '.card{background:#1E293B;padding:24px;border-radius:16px;max-width:360px;width:100%;text-align:center}'
                'input{width:100%;padding:12px;border-radius:10px;border:1px solid #475569;background:#0F172A;color:#fff;font-size:16px;text-align:center;box-sizing:border-box;margin:12px 0}'
                'button{width:100%;padding:12px;border:0;border-radius:10px;background:#0E7C66;color:#fff;font-size:16px;font-weight:700;cursor:pointer}</style></head>'
                '<body><div class="card"><h2>ERTH — رمز دخول الشبكة المحلية</h2>'
                '<p style="font-size:13px;color:#94A3B8">أدخل رمز الشبكة من ملف .access_token على الكمبيوتر أو من إعدادات التشغيل.</p>'
                '<form method="POST" action="/"><input type="password" name="token" placeholder="أدخل الرمز" required autofocus>'
                '<button type="submit">دخول</button></form></div></body></html>'
            )
            self._send(401, html, "text/html; charset=utf-8")
        else:
            self._json({"ok": False, "error": "Unauthorized — رمز الوصول (LAN token) مطلوب"}, 401)
        return False, False

    def _agent_route(self, path, raw=b""):
        if not path.startswith("/api/v1/"):
            return False
        try:
            body = json.loads(raw or b"{}")
            if not isinstance(body, dict):
                raise ValueError
            query = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            auth = self.headers.get("Authorization", "")
            status, result = workspace.request(self.command, path[8:], auth, query, body)
            if status==200 and path=="/api/v1/inbox":
                result["tasks"]=team.inbox(result["agent"])
                if result["tasks"]:result["idle"]=False
            if status==200 and result.get("taskId"):
                if not team.answer(result["agent"],result["taskId"],body.get("reply")):
                    return self._json({"error":"انتهت المهمة أو لم تُسند إليك"},409) or True
            if status == 200 and result.get("duplicate") is False:
                set_status(result["agent"],"done")
                emit(result["agent"], "bridge", body["text"], to_agent="user", tldr=body.get("tldr",""))
            self._json(result, status)
        except (ValueError, TypeError):
            self._json({"error": "بيانات غير صالحة. لا ترسل المفاتيح في الرسائل."}, 400)
        return True

    def _manage(self, path, raw):
        try:
            if self.headers.get("Sec-Fetch-Site", "same-origin") not in ("same-origin", "none"):
                raise ValueError
            if self.headers.get_content_type() != "application/json":
                raise ValueError
            origin = self.headers.get("Origin")
            if origin and urllib.parse.urlsplit(origin).netloc != self.headers.get("Host"):
                raise ValueError
            body = json.loads(raw)
            aid = body.get("agent_id") or body.get("agent")
            agent = next(a for a in default_roster() if a["id"] == aid and a.get("category") in ("cloud", "local"))
            from core.providers import load_assignments
            base = f"http://127.0.0.1:{self.server.server_port}"
            if agent["category"] == "cloud":
                base = (os.getenv("ERTH_BRIDGE_URL") or load_assignments().get("tunnel_url") or base).rstrip("/")
            result = workspace.manage(path.split("/")[-1], agent, base)
            self._send(200, json.dumps(result), extra_headers={"Cache-Control": "no-store"})
        except (ValueError, StopIteration, AttributeError, TypeError):
            self._json({"error": "راجع الوكيل وعنوان جسر ERTH في إعدادات الربط"}, 400)

    def _read_payload(self, path):
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length < 0:
                raise ValueError
        except ValueError:
            self._json({"error": "طول غير صالح"}, 400)
            return None
        if path.startswith("/api/knowledge/") and length > 16500000:
            self._json({"error":"قسّم الملف إلى أجزاء أصغر"},413)
            return None
        if length > 1048576 and (path=="/api/people" or path.startswith("/api/v1/") or getattr(self.server, "agents_only", False)):
            self._json({"error": "الطلب أكبر من الحد المسموح"}, 413)
            return None
        return self.rfile.read(length)

    def do_PATCH(self):
        path = urllib.parse.urlsplit(self.path).path
        raw = self._read_payload(path)
        if raw is not None and not self._agent_route(path, raw):
            self._send(404, b"")

    do_PUT = do_PATCH

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if self._agent_route(path):
            return
        guide = re.fullmatch(r"/install/([\w-]+)\.md", path)
        if guide and any(a["id"] == guide[1] for a in default_roster()):
            from core.providers import load_assignments
            agent = next(a for a in default_roster() if a["id"]==guide[1])
            base = f"http://127.0.0.1:{self.server.server_port}"
            if agent.get("category") == "cloud":
                base = (os.getenv("ERTH_BRIDGE_URL") or load_assignments().get("tunnel_url") or base).rstrip("/")
            try:
                message = workspace.manage("prepare",agent,base)["message"]
            except ValueError:
                return self._json({"error":"راجع رابط الجسر"},400)
            self._send(200, workspace.guide(guide[1])+"\n"+message, "text/markdown; charset=utf-8")
            return
        if getattr(self.server, "agents_only", False):
            return self._send(404, b"")
        ok_auth, set_cookie = self._check_lan_auth(path)
        if not ok_auth:
            return
        if path in ("/download","/api/desktop","/ERTH-Windows.zip"):
            from core.desktop import serve
            return serve(self,path)
        # --- جسر الربط (ERTH Bridge): صندوق الوارد وحالة كود الربط للوكيل الخارجي ---
        m = re.match(r"^/bridge/([^/]+)/inbox$", path)
        if m:
            from core.bridge import poll_inbox, get_pairing
            code = m.group(1)
            msgs = poll_inbox(code)
            if msgs is None:
                self._json({"ok": False, "error": "كود ربط غير صالح أو منتهٍ"}, 404)
                return
            p = get_pairing(code)
            self._json({"ok": True, "messages": msgs, "agent": p["agent_id"] if p else ""})
            return
        m = re.match(r"^/bridge/([^/]+)/status$", path)
        if m:
            from core.bridge import get_pairing
            code = m.group(1)
            p = get_pairing(code)
            if not p:
                self._json({"ok": False, "error": "كود ربط غير صالح أو منتهٍ"}, 404)
                return
            self._json({
                "ok": True,
                "code": code,
                "agent_id": p["agent_id"],
                "label": p["label"],
                "status": p["status"],
                "last_seen": p["last_seen"],
                "connected": p["status"] == "connected",
            })
            return
        # --- مسارات الدخول الحقيقي (ERTH Auth) ---
        if path == "/api/auth/me":
            from core.auth import extract_session_token, get_session
            tok = extract_session_token(self.headers)
            user = get_session(tok)
            self._json({"ok": True, "authenticated": bool(user), "user": user})
            return
        if path == "/api/auth/magic":
            from core.auth import verify_magic_token
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            mtok = (qs.get("token") or [""])[0]
            res = verify_magic_token(mtok)
            if res.get("ok"):
                self.send_response(302)
                self.send_header("Set-Cookie", f"erth_session={res['token']}; HttpOnly; SameSite=Lax; Path=/; Max-Age={60*60*24*30}")
                self.send_header("Location", "/?screen=home")
                self.end_headers()
            else:
                self._send(400, f"<!DOCTYPE html><html lang='ar' dir='rtl'><body style='font-family:sans-serif;background:#0F172A;color:#fff;padding:40px;text-align:center'><h2>تعذّر الدخول</h2><p>{res.get('error','')}</p><a href='/' style='color:#34D399'>العودة إلى ERTH</a></body></html>", "text/html; charset=utf-8")
            return
        if path == "/api/auth/google/status":
            from core.auth import google_oauth_status
            host_hdr = self.headers.get("Host") or f"127.0.0.1:{self.server.server_port}"
            scheme = "https" if self.headers.get("X-Forwarded-Proto") == "https" else "http"
            self._json(google_oauth_status(f"{scheme}://{host_hdr}"))
            return
        if path == "/api/auth/google/start":
            from core.auth import google_auth_url
            host_hdr = self.headers.get("Host") or f"127.0.0.1:{self.server.server_port}"
            scheme = "https" if self.headers.get("X-Forwarded-Proto") == "https" else "http"
            url, info = google_auth_url(f"{scheme}://{host_hdr}")
            if not url:
                self._json({"ok": False, **info}, 400)
                return
            self.send_response(302)
            self.send_header("Location", url)
            self.end_headers()
            return
        if path == "/api/auth/google/callback":
            from core.auth import google_exchange_code
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            code = (qs.get("code") or [""])[0]
            state = (qs.get("state") or [""])[0]
            host_hdr = self.headers.get("Host") or f"127.0.0.1:{self.server.server_port}"
            scheme = "https" if self.headers.get("X-Forwarded-Proto") == "https" else "http"
            try:
                res = google_exchange_code(code, state, f"{scheme}://{host_hdr}")
            except Exception as e:
                res = {"ok": False, "error": str(e)}
            if res.get("ok"):
                self.send_response(302)
                self.send_header("Set-Cookie", f"erth_session={res['token']}; HttpOnly; SameSite=Lax; Path=/; Max-Age={60*60*24*30}")
                self.send_header("Location", "/?screen=home")
                self.end_headers()
            else:
                self._send(400, f"<!DOCTYPE html><html lang='ar' dir='rtl'><body style='font-family:sans-serif;background:#0F172A;color:#fff;padding:40px;text-align:center'><h2>تعذّر الدخول عبر Google</h2><p>{res.get('error','')}</p><a href='/' style='color:#34D399'>العودة إلى ERTH</a></body></html>", "text/html; charset=utf-8")
            return
        if path == "/api/agents/catalog":
            try:
                from core.local_agents import detect_cli_agents, get_cloud_catalog, CLOUD_COLLAPSED_COUNT, LOCAL_COLLAPSED_COUNT
                from core.providers import load_assignments
                cloud = get_cloud_catalog()
                local = detect_cli_agents()
                assign = load_assignments()
                custom = []
                for ca in (assign.get("custom_agents") or []):
                    cat = (ca.get("category") or "").lower()
                    if cat not in ("cloud", "local", "api"):
                        cat = "cloud" if ca.get("kind") == "cloud_only" else "local"
                    entry = dict(ca)
                    entry["category"] = cat
                    entry["connection_label"] = ca.get("connection_label") or (
                        "سحابة — ربط مباشر هنا" if cat == "cloud"
                        else ("API Key — مفتاح في .env" if cat == "api" else "على كمبيوترك — ربط محلي")
                    )
                    custom.append(entry)
                for item in local:
                    item["category"] = "local"
                enrich(cloud + local + custom)
                self._json({
                    "ok": True,
                    "cloud": cloud,
                    "cloud_collapsed": CLOUD_COLLAPSED_COUNT,
                    "local": local,
                    "local_collapsed": LOCAL_COLLAPSED_COUNT,
                    "custom": custom,
                    "tunnel_url": assign.get("tunnel_url", ""),
                    "any_connected": any(x.get("connected") for x in cloud + local) or any(x.get("connected") for x in custom),
                })
            except Exception as e:
                self._json({"ok": False, "error": str(e)}, 500)
            return
        if path == "/favicon.ico":
            p = os.path.join(STATIC_DIR, "erth_logo_pro.jpg")
            if os.path.exists(p):
                with open(p, "rb") as f:
                    self._send(200, f.read(), "image/jpeg")
            else:
                self._send(204, b"", "image/x-icon")
            return
        if path in ("/api/windows/status","/api/platform/detect"):
            from core.windows_detect import detect_windows_apps
            self._json({"ok": True, **detect_windows_apps()})
            return
        if path == "/manifest.webmanifest":
            p = os.path.join(STATIC_DIR, "manifest.webmanifest")
            if os.path.exists(p):
                with open(p, "rb") as f:
                    self._send(200, f.read(), "application/manifest+json; charset=utf-8")
            else:
                self._send(404, "not found")
            return
        if path == "/sw.js":
            p = os.path.join(STATIC_DIR, "sw.js")
            if os.path.exists(p):
                with open(p, "rb") as f:
                    self._send(200, f.read(), "application/javascript; charset=utf-8")
            else:
                self._send(404, "not found")
            return
        if path in ("/", "/index.html"):
            p = os.path.join(STATIC_DIR, "index.html")
            if os.path.exists(p):
                with open(p, encoding="utf-8") as f:
                    hdrs = {"Set-Cookie": f"mf_token={LAN_TOKEN}; HttpOnly; SameSite=Lax; Path=/"} if (set_cookie and LAN_TOKEN) else None
                    self._send(200, f.read(), "text/html; charset=utf-8", extra_headers=hdrs)
            else:
                self._send(404, "index.html غير موجود في مجلد static")
            return
        if path == "/api/manager":
            return self._json(dict(settings=team.settings(),roles=list(team.ROLES),run=team.snapshot()))
        if path == "/api/state":
            with STATE["lock"]:
                self._json({
                    "messages": STATE["messages"][-400:],
                    "status": STATE["status"],
                    "template": STATE["template"],
                    "outputs": STATE["last_outputs"], "drawing_id":drawing_id(STATE.get("drawing")),
                    "metrics": STATE["metrics"],
                })
            return
        if path == "/api/sim/events":
            try:
                from core.sim_replay import manifest_scene
                files = _recent_cad_files()
                if not files:
                    return self._json(dict(ok=False,error="ارفع لوحة DXF أو DWG لبدء المعاينة"))
                self._json(dict(manifest_scene(self._current_plan(files[0])),drawing_id=drawing_id(files[0])))
            except Exception as e:
                self._json({"ok": False, "error": str(e)}, 500)
            return
        if path == "/api/rft/state":
            try:
                from core.rft_engine import get_state
                self._json(get_state())
            except Exception as e:
                self._json({"ok": False, "error": str(e)}, 500)
            return
        if path == "/api/config/connections":
            try:
                from core.providers import get_connections_snapshot, load_assignments
                from core.local_agents import detect_cli_agents
                assign = load_assignments()
                roster = default_roster()
                self._json({
                    "ok": True,
                    "providers": get_connections_snapshot(),
                    "cli": detect_cli_agents(),
                    "roster": roster,
                    "default_provider": assign.get("default_provider", ""),
                    "tunnel_url": assign.get("tunnel_url", ""),
                    "custom_agents": assign.get("custom_agents", []),
                })
            except Exception as e:
                self._json({"ok": False, "error": str(e)}, 500)
            return
        if path == "/api/roster":
            roster = default_roster()
            try:
                from core.providers import build_providers, load_assignments
                assign = load_assignments()
                provs = build_providers()
                for a in roster:
                    eff = a.get("provider")
                    if eff:
                        p = provs.get(eff)
                        a["effective_provider"] = eff
                        a["provider_ready"] = eff=="quantity_local" or bool(p and p.available())
                        a["provider_stub"] = bool(p and getattr(p, "is_stub", False))
            except Exception:
                pass
            active=team.snapshot()
            with STATE["lock"]:
                for a in roster:
                    a["status"] = STATE["status"].get(a["id"], "idle")
            if active:
                for a in roster:
                    assigned=[t for t in active["tasks"] if t["owner"]==a["id"]]
                    if assigned:
                        a["status"]=next((t["status"] for t in assigned if t["status"]=="working"),assigned[-1]["status"])
                    if a["id"]=="manager":a["status"]=active["state"]
            self._json({"roster": roster, "template": STATE["template"]})
            return
        if path == "/api/outputs":
            outs = STATE.get("last_outputs") or {}
            self._json({"word": os.path.basename(outs.get("word", "")) if outs.get("word") else "",
                        "excel": os.path.basename(outs.get("excel", "")) if outs.get("excel") else ""})
            return
        if path == "/api/preview":
            # بيانات الرسم الحية (مجموعات حسب الطبقة) لرسمها متدرجًا في الواجهة
            try:
                files = _recent_cad_files()
                if not files:
                    self._json({"ok": False, "error": "لا توجد لوحة بعد — ارفع DXF/DWG"})
                    return
                src = files[-1]
                if src.lower().endswith(".dwg"):
                    from core.dwg_convert import convert_dwg_to_dxf
                    src = convert_dwg_to_dxf(src)
                from core.preview import extract_preview
                data = extract_preview(src)
                data["ok"] = True
                self._json(data)
            except Exception as e:
                self._json({"ok": False, "error": str(e)})
            return
        if path.startswith("/fonts/"):
            name = os.path.basename(path)
            p = os.path.join(FONTS_DIR, name)
            if os.path.exists(p):
                mime, _ = mimetypes.guess_type(p)
                with open(p, "rb") as f:
                    self._send(200, f.read(), mime or "font/ttf")
            else:
                self._send(404, "font not found")
            return
        if path.startswith("/static/"):
            p = os.path.join(STATIC_DIR, os.path.basename(path))
            if os.path.exists(p):
                mime, _ = mimetypes.guess_type(p)
                with open(p, "rb") as f:
                    self._send(200, f.read(), mime or "text/plain")
            else:
                self._send(404, "not found")
            return
        if path.startswith("/download/"):
            outs = STATE.get("last_outputs") or {}
            kind = path.split("/")[-1]
            target = outs.get(kind)
            if target and os.path.exists(target):
                with open(target, "rb") as f:
                    data = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                filename = urllib.parse.quote(os.path.basename(target))
                self.send_header("Content-Disposition", "attachment; filename*=UTF-8''"+filename)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            else:
                self._send(404, "لا توجد ملفات بعد — شغّل الحصر أولًا")
            return
        self._send(404, "not found")

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        raw = self._read_payload(path)
        if raw is None:
            return

        if self._agent_route(path, raw):
            return
        if getattr(self.server, "agents_only", False):
            return self._send(404, b"")
        if path == "/" and (LAN_TOKEN or _is_localhost(self.client_address[0])):
            import secrets
            supplied = urllib.parse.parse_qs(raw.decode("utf8","replace")).get("token", [""])[0]
            if not LAN_TOKEN:
                return self._send(303,b"",extra_headers={"Location":"/"})
            if secrets.compare_digest(supplied.encode(), LAN_TOKEN.encode()):
                return self._send(303,b"",extra_headers={"Location":"/","Cache-Control":"no-store","Set-Cookie":f"mf_token={LAN_TOKEN}; HttpOnly; SameSite=Lax; Path=/"})
        if not self._check_lan_auth(path)[0]:
            return
        if path in ("/api/people","/api/desktop/email"):
            from api.community import handle
            host = _get_lan_ip() if LAN_TOKEN else "127.0.0.1"
            return handle(self,path,raw,f"http://{host}:{self.server.server_port}/download")
        if path.startswith("/api/knowledge/"):
            from api.knowledge import dispatch
            try:
                if self.headers.get_content_type() != "application/json" or self.headers.get("Sec-Fetch-Site") == "cross-site":
                    return self._json({"error":"طلب غير مسموح"},403)
                data = json.loads(raw)
                if not isinstance(data,dict):
                    raise TypeError
                result = dispatch(path.rsplit("/",1)[1],data)
                return self._send(200,json.dumps(result,ensure_ascii=False),extra_headers={"Cache-Control":"no-store"})
            except ValueError as exc:
                return self._json({"error":str(exc) if str(exc)[:1] >= "ء" else "تحقق من البيانات المدخلة"},400)
            except (KeyError,TypeError):
                return self._json({"error":"بيانات غير مكتملة"},400)
            except Exception:
                return self._json({"error":"تعذر فتح فهرس المشروع. تحقق من مساحة التخزين."},500)
        if path in ("/api/link/prepare", "/api/link/issue", "/api/link/revoke"):
            return self._manage(path, raw)

        # --- مسارات الدخول الحقيقي (ERTH Auth POST) ---
        if path == "/api/auth/email/request":
            try:
                body = json.loads(raw.decode("utf-8")) if raw else {}
                from core.auth import request_email_login
                host_hdr = self.headers.get("Host") or f"127.0.0.1:{self.server.server_port}"
                scheme = "https" if self.headers.get("X-Forwarded-Proto") == "https" else "http"
                res = request_email_login(body.get("email", ""), f"{scheme}://{host_hdr}")
                self._json(res, 200 if res.get("ok") else 400)
            except Exception as e:
                self._json({"ok": False, "error": str(e)}, 400)
            return

        if path == "/api/auth/email/verify":
            try:
                body = json.loads(raw.decode("utf-8")) if raw else {}
                from core.auth import verify_email_code
                res = verify_email_code(body.get("email", ""), body.get("code", ""))
                if not res.get("ok"):
                    self._json(res, 400)
                    return
                hdrs = {"Set-Cookie": f"erth_session={res['token']}; HttpOnly; SameSite=Lax; Path=/; Max-Age={60*60*24*30}"}
                self._send(
                    200,
                    json.dumps({"ok": True, "user": res["user"]}, ensure_ascii=False),
                    extra_headers=hdrs,
                )
            except Exception as e:
                self._json({"ok": False, "error": str(e)}, 400)
            return

        if path == "/api/auth/logout":
            from core.auth import extract_session_token, revoke_session
            tok = extract_session_token(self.headers)
            revoke_session(tok)
            self._send(
                200,
                json.dumps({"ok": True}, ensure_ascii=False),
                extra_headers={"Set-Cookie": "erth_session=; HttpOnly; SameSite=Lax; Path=/; Max-Age=0"},
            )
            return

        approval=self.headers.get("X-ERTH-Approval")
        if path in ("/api/export","/api/runfile","/api/rft/export_bbs","/api/revit/build","/api/cad/draw","/api/asd/send","/api/config/test"):
            if approval!="write" or self.headers.get("Sec-Fetch-Site")=="cross-site":
                return self._json({"error":"يلزم اعتماد المستخدم"},403)
            if self.headers.get("X-ERTH-Drawing",drawing_id(STATE.get("drawing")) or "")!=(drawing_id(STATE.get("drawing")) or ""):
                return self._json({"error":"تغيرت اللوحة"},409)
        if path in ("/api/manager/settings","/api/manager/resolve","/api/manager/local"):
            try:
                if self.headers.get_content_type()!="application/json" or self.headers.get("Sec-Fetch-Site")=="cross-site":
                    return self._json({"error":"طلب غير مسموح"},403)
                body=json.loads(raw)
                if path.endswith("local"):
                    from core.providers import load_assignments,save_assignments
                    if approval!="write":
                        return self._json({"error":"اعتمد ربط مزود الحسابات المحلي"},403)
                    assignments=load_assignments()
                    missing=[a["id"] for a in default_roster() if a["id"] in team.ROLES and not team.source(a)]
                    for aid in missing:
                        assignments["agents"].setdefault(aid,{})["provider"]="quantity_local"
                    save_assignments(assignments)
                    emit("manager","system",f"ربط {len(missing)} تخصص بمزود الحسابات المحلي")
                elif path.endswith("settings"):
                    team.configure(body,{a["id"] for a in default_roster() if a["kind"] not in ("system","cli")})
                else:
                    if body["choice"]=="approve" and approval!="write":
                        return self._json({"error":"يلزم اعتماد التسليم"},403)
                    team.resolve(body["id"],body["choice"],STATE.get("drawing"),WRITES)
                return self._json({"ok":True})
            except (ValueError,TypeError,KeyError):
                return self._json({"error":"راجع الإعدادات والمهمة النشطة"},400)
        if path == "/api/chat":
            if self.headers.get("Sec-Fetch-Site")=="cross-site" or self.headers.get_content_type()!="application/json":
                return self._json({"error":"طلب غير مسموح"},403)
            try:
                body = json.loads(raw.decode("utf-8"))
                if not isinstance(body,dict) or not isinstance(body.get("text"),str):
                    raise ValueError
            except Exception:
                body = {}
            text = (body.get("text") or "").strip()
            template = body.get("template") or "auto"
            if template not in ("auto","mention","manager","direct"):
                return self._json({"error":"وضع غير معروف"},400)
            if not text:
                self._json({"ok": False, "error": "رسالة فارغة"})
                return
            if clean(text) != text:
                return self._json({"error":"لا ترسل مفتاح الربط في الشات"}, 400)
            if text.startswith("/rag "):
                from ai.workflow import chat_lookup
                try:
                    return self._json({"ok":True,**chat_lookup(text[5:],emit)})
                except ValueError as exc:
                    return self._json({"error":str(exc)},400)
            from core.commands import parse_command
            action = parse_command(text)
            tags=re.findall(r"@([\w\-]+)",text.lower())
            if action and action!="boq":
                if action.startswith("export:") and approval!="write":
                    return self._json({"error":"اعتماد كتابة ملف التصدير","approval":"write"},403)
                return self._command(action,text,body)
            opts=team.settings()
            if action=="boq" and (template=="direct" or not opts["enabled"]):
                if approval!="write":
                    return self._json({"error":"اعتماد إنشاء Word وExcel","approval":"write"},403)
                return self._command(action,text,body)
            roster=default_roster()
            selected=[a for a in roster if a["id"]!="manager" and a["id"].lower() in tags]
            if set(tags)-{a["id"].lower() for a in selected}-{"manager"}:
                return self._json({"error":"اسم الوكيل غير موجود"},400)
            if selected and not action and "manager" not in tags:
                if approval!="send":
                    return self._json({"error":"إرسال النص إلى "+"، ".join(a["label"] for a in selected),"approval":"send"},403)
                if not SLOTS.acquire(blocking=False):
                    return self._json({"error":"طابور المهام ممتلئ"},429)
                for a in selected:emit("user","user",text,to_agent=a["id"])
                CHAT.submit(process_message,text,selected).add_done_callback(lambda _:SLOTS.release())
                return self._json({"ok":True})
            if re.match(r"^(لا |ممنوع |بلاش |ما تعمل)",text):return self._json({"error":"لم يتم تشغيل أي إجراء"},400)
            managed=template=="manager" or "manager" in tags or template=="auto" and opts["enabled"]
            if not managed or template=="auto" and not action and "manager" not in tags and not any(re.search(r[3],text) for r in team.ROLES.values()):
                return self._json({"error":"حدّد أمرًا هندسيًا أو اختر وضع المدير أو وكيلًا بـ @"},400)
            path=STATE.get("drawing")
            if not path and action:
                return self._json({"error":"ارفع لوحة أولاً"},400)
            if body.get("drawing_id",drawing_id(path))!=drawing_id(path):
                return self._json({"error":"تغيرت اللوحة"},409)
            recipients=[a["label"]+" ("+team.source(a)+")" for a in roster if team.source(a) and (a["id"] in team.ROLES or a.get("connected") or a["id"] in opts["manual"].values())]
            if recipients and approval!="send":
                return self._json({"error":"إرسال الطلب والقياسات والأسعار ومقترحات الفريق للمزودين حسب التوزيع وإعادة التوجيه · "+"، ".join(recipients),"approval":"send"},403)
            try:
                emit("user","user",text,to_agent="manager")
                uid=team.start(text,action or "advisory",path,self._current_plan(path) if path else None,roster,emit,deliver)
                return self._json({"ok":True,"run":uid})
            except ValueError as exc:
                return self._json({"error":str(exc)},409)

        if path == "/api/upload":
            if (team.snapshot() or {}).get("state") in ("running","writing","approval","conflict"):
                return self._json({"error":"أكمل أو ألغ المهمة قبل تغيير اللوحة"},409)
            # رفع بسيط: JSON {name, data_base64}
            try:
                import base64
                body = json.loads(raw.decode("utf-8"))
                name = os.path.basename(body.get("name") or "drawing.dxf")
                if not name.lower().endswith((".dxf",".dwg")) or any(ord(c)<32 for c in name):
                    raise ValueError("اختر لوحة DWG أو DXF")
                data = base64.b64decode(body.get("data_base64") or "",validate=True)
                os.makedirs(UPLOAD_DIR, exist_ok=True)
                import tempfile, shutil
                folder = tempfile.mkdtemp(dir=UPLOAD_DIR)
                p = os.path.join(folder, name)
                try:
                    with open(p,"wb") as f:
                        f.write(data)
                    plan = self._current_plan(p)
                    if not plan["elements"]:
                        raise ValueError("لا توجد عناصر قابلة للعرض في اللوحة")
                    from core.sim_replay import manifest_scene
                    json.dumps(manifest_scene(plan),allow_nan=False)
                except Exception:
                    shutil.rmtree(folder,ignore_errors=True)
                    raise
                from core import rft_engine
                with STATE["lock"]:
                    rft_engine.clear_all()
                    STATE.update(drawing=p,last_outputs=None,plan=plan)
                emit("system", "system", f"تم رفع اللوحة: {name} ({len(data)//1024} KB)")
                self._json({"ok": True, "name": name, "path": p,"drawing_id":drawing_id(p)})
            except Exception as e:
                self._json({"ok": False, "error": str(e)}, 400)
            return

        if path == "/api/runfile":
            try:
                body = json.loads(raw.decode("utf-8"))
                drawings = _recent_cad_files()
                p = body.get("path") or (drawings[-1] if drawings else "")
                if not p or p not in drawings or not os.path.isfile(p):
                    self._json({"ok": False, "error": "المسار غير موجود"}, 400)
                    return
                emit("user", "user", f"تشغيل الحصر على: {os.path.basename(p)}")
                WRITES.submit(self._runfile_bg,p)
                self._json({"ok": True})
            except Exception as e:
                self._json({"ok": False, "error": str(e)}, 400)
            return

        if path in ("/api/revit/status", "/api/cad/status", "/api/asd/status"):
            try:
                if path == "/api/revit/status":
                    from core.revit_bridge import revit_status
                    st = revit_status()
                elif path == "/api/asd/status":
                    from core.asd_bridge import asd_status
                    st = asd_status()
                else:
                    from core.autocad_bridge import autocad_status
                    st = autocad_status()
                self._json({"ok": True, "status": st})
            except Exception as e:
                self._json({"ok": False, "error": str(e)}, 400)
            return

        if path in ("/api/revit/build", "/api/cad/draw", "/api/asd/send"):
            if self.headers.get("X-ERTH-Approval") != "write":
                return self._json({"error":"يلزم اعتماد الكتابة من الواجهة"},403)
            files = _recent_cad_files()
            if not files:
                return self._json({"error":"ارفع لوحة أولاً"},400)
            WRITES.submit(self._dispatch_bg, path, files[0])
            self._json({"ok": True})
            return

        if path == "/api/export":
            try:
                body = json.loads(raw.decode("utf-8")) if raw else {}
            except Exception:
                body = {}
            kind = body.get("kind") if isinstance(body,dict) else None
            from core.exports import EXPORTERS
            if not isinstance(kind,str) or kind not in EXPORTERS and kind != "revit_pkg":
                return self._json({"error":"تصدير غير معروف"},400)
            drawings = _recent_cad_files()
            if not drawings:
                return self._json({"error":"ارفع لوحة أولاً"},400)
            if STATE.get("last_outputs"):
                STATE["last_outputs"].pop(kind,None)
            WRITES.submit(self._export_bg, kind, drawings[-1])
            self._json({"ok": True})
            return

        # --- استوديو التسليح RFT (طراز EL RFT) ---
        if path == "/api/rft/prepare":
            try:
                from core.rft_engine import prepare_full_project
                snap = prepare_full_project(self._current_plan())
                emit("asd", "result",
                     f"تقدير وفق قواعد التسليح: تم تجهيز {len(snap['elements'])} عنصر إنشائي و{len(snap['bars'])} بند تسليح بإجمالي {snap['summary']['total_ton']} طن.",
                     to_agent="revit", pass_num=2)
                self._json(snap)
            except Exception as e:
                self._json({"ok": False, "error": str(e)}, 400)
            return

        if path == "/api/rft/generate":
            try:
                body = json.loads(raw.decode("utf-8")) if raw else {}
                from core.rft_engine import generate_element_rebar, get_state
                res = generate_element_rebar(body)
                el = res["element"]
                emit("structure", "result",
                     f"تم تسليح {el['name']}: {len(res['bars_created'])} بند حديد (الأشاير والكانات الداخلية محسوبة).",
                     to_agent="asd", element_id=el["id"])
                self._json({"ok": True, "created": res, "state": get_state()})
            except Exception as e:
                self._json({"ok": False, "error": str(e)}, 400)
            return

        if path == "/api/rft/action":
            try:
                body = json.loads(raw.decode("utf-8")) if raw else {}
                op = body.get("op")
                from core import rft_engine as rft
                if op == "lap_splice":
                    r = rft.apply_lap_splices(body.get("stock_length", 12.0), body.get("lap_factor", 50))
                    emit("asd", "result", f"تطبيق Lap Splice & Staggering على {r['spliced_groups']} مجموعة أسياخ (طول السيخ {r['stock_length']}م).", to_agent="review")
                elif op == "cancel_lap":
                    r = rft.cancel_lap_splices()
                    emit("asd", "result", f"تم إلغاء الوصلات واسترجاع {r['restored']} بند تسليح أصلي.", to_agent="revit")
                elif op == "split":
                    r = rft.split_rebar(body.get("bar_id", ""), body.get("max_len", 6.0))
                    if not r.get("ok"):
                        self._json(r, 400)
                        return
                    emit("asd", "result", f"Split Rebar: تم تقسيم السيخ {body.get('bar_id')} إلى {r['pieces']} قطع.", to_agent="revit")
                elif op == "add_extra":
                    r = rft.add_additional_bars(body.get("host_id", ""), body.get("position", "top"),
                                                body.get("d_mm", 16), body.get("count", 2), body.get("length_m", 2.4))
                    if not r.get("ok"):
                        self._json(r, 400)
                        return
                    emit("structure", "result", f"إضافة حديد إضافي ({body.get('position')}) للعنصر {body.get('host_id')}.", to_agent="asd")
                elif op == "inner_stirrups":
                    r = rft.generate_all_inner_stirrups()
                    emit("asd", "result", f"تم توليد الكانات الداخلية لـ {r['added']} عمود/حائط بضغطة واحدة.", to_agent="revit")
                elif op == "detailing":
                    views = rft.generate_detailing_views()
                    emit("revit", "result", f"أمر Detailing: تم إعداد قائمة بأسماء {len(views)} لوحة مقترحة (Plans / Sections / Callouts).", to_agent="review", pass_num=3)
                    r = {"views": len(views)}
                elif op == "delete_element":
                    r = rft.delete_element(body.get("element_id", ""))
                elif op == "clear_all":
                    r = rft.clear_all()
                else:
                    self._json({"ok": False, "error": f"أمر غير معروف: {op}"}, 400)
                    return
                self._json({"ok": True, "result": r, "state": rft.get_state()})
            except Exception as e:
                self._json({"ok": False, "error": str(e)}, 400)
            return

        if path == "/api/rft/export_bbs":
            try:
                from core.rft_engine import export_bbs_and_revit
                from core.rft_engine import get_state
                drawing=STATE.get("drawing")
                if not get_state()["bars"]:
                    raise ValueError("لا توجد بنود تسليح للتصدير")
                res = export_bbs_and_revit(output_dir(drawing) if drawing else OUT_DIR)
                publish(drawing,bbs=res["bbs_path"],rft_revit=res["pyrevit_path"])
                emit("asd", "result",
                     f"تصدير BBS & pyRevit جاهز: {res['bbs_filename']} ({res['bars_count']} سيخ — {res['total_ton']} طن) + {res['pyrevit_filename']}.",
                     to_agent="revit")
                self._json(res)
            except Exception as e:
                self._json({"ok": False, "error": str(e)}, 400)
            return

        # --- حفظ مفاتيح المزودات وإعدادات النفق ---
        if path == "/api/config/save":
            try:
                body = json.loads(raw.decode("utf-8")) if raw else {}
                from core.providers import save_env, load_assignments, save_assignments
                env_updates = body.get("env") or {}
                if env_updates:
                    save_env(env_updates)
                assign = load_assignments()
                if "default_provider" in body:
                    assign["default_provider"] = body["default_provider"]
                if "tunnel_url" in body:
                    assign["tunnel_url"] = (body["tunnel_url"] or "").strip().rstrip("/")
                save_assignments(assign)
                emit("system", "system", "تم حفظ إعدادات الربط والنماذج بنجاح في ملف .env المحلي.")
                self._json({"ok": True})
            except Exception as e:
                self._json({"ok": False, "error": str(e)}, 400)
            return

        # --- تعيين مزود/موديل/ويب هوك لوكيل محدد ---
        if path == "/api/config/assign":
            try:
                body = json.loads(raw.decode("utf-8")) if raw else {}
                aid = (body.get("agent_id") or "").strip()
                if not aid:
                    self._json({"ok": False, "error": "agent_id مطلوب"}, 400)
                    return
                from core.providers import load_assignments, save_assignments
                assign = load_assignments()
                assign.setdefault("agents", {})
                cur = assign["agents"].get(aid, {})
                for k in ("provider", "model", "webhook_url", "role"):
                    if k in body:
                        cur[k] = body[k]
                assign["agents"][aid] = cur
                save_assignments(assign)
                emit("system", "system", f"تم تحديث ربط الوكيل @{aid} → {cur.get('provider') or 'الافتراضي'} {cur.get('model') or ''}")
                self._json({"ok": True, "assignment": cur})
            except Exception as e:
                self._json({"ok": False, "error": str(e)}, 400)
            return

        # --- اختبار اتصال مزود نموذج حيًا ---
        if path == "/api/config/test":
            try:
                body = json.loads(raw.decode("utf-8")) if raw else {}
                pid = (body.get("provider") or "").strip()
                mdl = (body.get("model") or "").strip() or None
                from core.providers import test_provider
                res = test_provider(pid, model_override=mdl)
                self._json(res)
            except Exception as e:
                self._json({"ok": False, "error": str(e)}, 400)
            return

        # --- إضافة أو حذف وكيل مخصص ---
        if path == "/api/config/custom_agent":
            try:
                body = json.loads(raw.decode("utf-8")) if raw else {}
                from core.providers import load_assignments, save_assignments
                assign = load_assignments()
                customs = assign.setdefault("custom_agents", [])
                if body.get("action") == "delete":
                    del_id = body.get("id")
                    assign["custom_agents"] = [c for c in customs if c.get("id") != del_id]
                    save_assignments(assign)
                    workspace.manage("revoke", {"id":del_id,"label":""}, "")
                    self._json({"ok": True})
                    return
                raw_label = (body.get("label") or body.get("name") or "").strip()
                if len(raw_label) > 80 or re.search(r"[<>\r\n]", raw_label) or workspace.SECRET.search(raw_label):
                    raise ValueError("استخدم اسماً قصيراً في سطر واحد")
                raw_id = (body.get("id") or "").strip().lower()
                cid = re.sub(r"[^a-zA-Z0-9_\-]", "", raw_id)
                if not cid and raw_label:
                    import hashlib
                    cid = "custom_" + hashlib.sha1(raw_label.encode("utf-8")).hexdigest()[:6]
                if cid in ("user","system","manager","planner","team","report_tool") or (cid and any(a["id"] == cid and a["group"] != "custom" for a in default_roster())):
                    raise ValueError("هذا المعرّف محجوز")
                if not cid:
                    self._json({"ok": False, "error": "يرجى إدخال اسم الوكيل المخصص."}, 400)
                    return
                category = (body.get("category") or "").strip().lower()
                if category not in ("cloud", "local", "api"):
                    category = "cloud" if body.get("kind") == "cloud_only" else "local"
                conn_label = (
                    "سحابة — ربط مباشر هنا" if category == "cloud"
                    else ("API Key — مفتاح في .env" if category == "api" else "على كمبيوترك — ربط محلي")
                )
                entry = {
                    "id": cid,
                    "label": raw_label or cid,
                    "code": (body.get("code") or cid.replace("custom_", "")[:6].upper()).strip().upper(),
                    "kind": "cloud_only" if category == "cloud" else ("provider" if category == "api" else (body.get("kind") or "provider")),
                    "category": category,
                    "connection_label": conn_label,
                    "color": body["color"] if re.fullmatch(r"#[a-fA-F0-9]{6}", body.get("color") or "") else ("#6366F1" if category == "cloud" else ("#0EA5E9" if category == "api" else "#8B5CF6")),
                    "provider": body.get("provider") or "",
                    "model": body.get("model") or "",
                    "webhook_url": body.get("webhook_url") or "",
                    "role": body.get("role") or f"وكيل مخصص ({conn_label})",
                }
                assign["custom_agents"] = [c for c in customs if c.get("id") != cid] + [entry]
                save_assignments(assign)
                emit("system", "system", f"تم إضافة وكيل جديد للمجموعة: @{cid} ({entry['label']}) — {conn_label}")
                self._json({"ok": True, "agent": entry})
            except Exception as e:
                self._json({"ok": False, "error": str(e)}, 400)
            return

        # --- إنشاء كود ربط لوكيل خارجي (يدعم agent و agent_id معًا) ---
        if path == "/api/pair":
            try:
                body = json.loads(raw.decode("utf-8")) if raw else {}
                agent_id = (body.get("agent_id") or body.get("agent") or "external").strip()
                if agent_id in ("user","system","manager","planner","team","report_tool",*team.ROLES) or agent_id in workspace.profiles():
                    raise ValueError("هذا المعرّف محجوز")
                label = (body.get("label") or agent_id).strip()
                from core.bridge import create_pairing, setup_message
                from core.providers import load_assignments
                assign = load_assignments()
                code = create_pairing(agent_id, label)
                tunnel = (assign.get("tunnel_url") or "").strip().rstrip("/")
                base_url = tunnel or f"http://127.0.0.1:{self.server.server_port}"
                tunnel_needed = ("127.0.0.1" in base_url) or ("localhost" in base_url)
                msgs = setup_message(label, code, base_url)

                self._json({
                    "ok": True,
                    "agent_id": agent_id,
                    "label": label,
                    "code": code,
                    "base_url": base_url,
                    "tunnel_needed": tunnel_needed,
                    "message_ar": msgs["ar"],
                    "message_en": msgs["en"],
                })
            except Exception as e:
                self._json({"ok": False, "error": str(e)}, 400)
            return

        # --- الجسر: نبضة اتصال ورسالة من الوكيل الخارجي ---
        m = re.match(r"^/bridge/([^/]+)/(heartbeat|message)$", path)
        if m:
            code, action = m.group(1), m.group(2)
            from core.bridge import heartbeat, get_pairing
            p = get_pairing(code)
            if not p:
                self._json({"ok": False, "error": "كود ربط غير صالح"}, 404)
                return
            if action == "heartbeat":
                hb = heartbeat(code)

                self._json({"ok": bool(hb)})
                return
            # message
            try:
                body = json.loads(raw.decode("utf-8")) if raw else {}
            except Exception:
                body = {}
            text = (body.get("text") or "").strip()
            if p["status"]=="expired" or workspace.SECRET.search(text) or p["agent_id"] in workspace.profiles():
                return self._json({"error":"استخدم جسر ERTH بالمفتاح"}, 403)
            if isinstance(body.get("taskId"),str) and body["taskId"]:
                ok=team.answer(p["agent_id"],body["taskId"],body.get("reply"))
                return self._json(dict(ok=ok),200 if ok else 409)
            if text:
                set_status(p["agent_id"], "working")
                emit(p["agent_id"], "bridge", text)
                set_status(p["agent_id"], "done")
            self._json({"ok": True})
            return

        self._send(404, "not found")

    def _runfile_bg(self, p):
        set_status("survey", "working")
        try:
            run_office_tool(p, emit_agent="survey")
            set_status("survey", "done")
        except Exception as e:
            emit("survey", "result", f"خطأ أثناء الحصر: {e}")
            set_status("survey", "error")

    def _command(self, action, text, body):
        files = _recent_cad_files()
        if not files:
            return self._json({"error":"ارفع لوحة أولاً"},400)
        drawing = files[0]
        if body.get("drawing_id",drawing_id(drawing)) != drawing_id(drawing):
            return self._json({"error":"تغيرت اللوحة، راجع الملف الحالي"},409)
        emit("user","user",text)
        op,_,kind = action.partition(":")
        result = dict(ok=True,action=op,kind=kind,drawing_id=drawing_id(drawing))
        if op in ("length","count"):
            plan = self._current_plan(drawing)
            if op=="length":
                value = round(sum(e["length"] for e in plan["elements"] if e["type"]=="wall"),4)
                label = "طول الحوائط بالمتر"
            else:
                value = plan["counts"].get(kind,0)
                label = {"door":"الأبواب","column":"الأعمدة","wall":"مقاطع الحوائط","window":"النوافذ"}[kind]
            result["value"]=value
            emit("survey","result",f"{os.path.basename(drawing)} · {label} = {value}")
        elif op in ("boq","export"):
            if op=="boq":
                WRITES.submit(self._runfile_bg,drawing)
            else:
                WRITES.submit(self._export_bg,kind,drawing)
            result["queued"]=True
            emit("system","system","في قائمة التنفيذ · "+os.path.basename(drawing))
        return self._json(result)

    def _current_plan(self, drawing=None):
        with STATE["lock"]:
            src = drawing or STATE.get("drawing")
            if not src:
                raise ValueError("ارفع لوحة أولاً")
            if src == STATE.get("drawing") and STATE.get("plan"):
                return STATE["plan"]
        original = src
        if src.lower().endswith(".dwg"):
            from core.dwg_convert import convert_dwg_to_dxf
            src = convert_dwg_to_dxf(src)
        from core.boq import load_config
        from core.element_plan import build_element_plan
        cfg = load_config(os.path.join(HERE, "config.json"))
        plan = build_element_plan(src, cfg)
        plan["source"]=os.path.basename(original)
        return plan

    def _report_results(self, agent, title, results, mock=False):
        ok = sum(1 for r in results if r.get("status") == "ok")
        errs = [r for r in results if r.get("status") == "error"]
        skips = [r for r in results if r.get("status") == "skipped"]
        tag = " [اختبار وهمي MOCK — مش البرنامج الحقيقي]" if mock else ""
        emit(agent, "result",
             f"{title}: نجح {ok} من {len(results)} عنصر{tag}\n"
             + (f"أخطاء ({len(errs)}): " + "؛ ".join(f"{r.get('id')}: {r.get('note','')}"[:120] for r in errs[:5]) + "\n" if errs else "")
             + (f"تخطي ({len(skips)}): " + "؛ ".join(str(r.get('id')) for r in skips[:8]) if skips else ""))
        for r in results:
            emit(agent,"result",f"{r.get('id')} · {r.get('status')} · {r.get('note','')}",element_id=r.get('id'))
        return ok, errs

    def _dispatch_bg(self, path, drawing):
        agent = {"revit": "revit", "cad": "cad", "asd": "asd"}[
            "revit" if "revit" in path else ("cad" if "cad" in path else "asd")]
        set_status(agent, "working")
        if not sys.platform.startswith("win") and agent in ("revit", "cad", "asd"):
            emit(agent, "result",
                 f"{agent.upper()} متاح فقط على ويندوز (التشغيل المباشر عبر COM/Add-in غير مدعوم على أندرويد/Termux أو لينكس). "
                 "البديل الجاهز هنا: صدّر الموديل بصيغة DXF / IFC / BBS / pyRevit وافتحه على جهاز ويندوز لتنفيذه داخل البرنامج.",
                 to_agent="planner")
            set_status(agent, "idle")
            return
        try:
            emit("manager","system","فحص الاتصال قبل التنفيذ",to_agent=agent)
            if drawing != STATE.get("drawing"):
                raise ValueError("تغيرت اللوحة قبل التنفيذ")
            plan = self._current_plan(drawing)
            emit(agent, "tool", f"خطة العناصر جاهزة: {len(plan['elements'])} عنصر ({plan.get('counts')}) — ببدأ الإرسال…")
            if "revit" in path:
                from core.revit_bridge import revit_status, build_in_revit, RevitNotDetected
                st = revit_status()
                if st["state"] == "not_detected":
                    emit(agent, "result",
                         "Revit غير متصل حاليًا (الجسر على 127.0.0.1:8766 مش بيرد). "
                         "الخطوة التالية: ابنِ إضافة MaktabFannyBridge (revit_addin/) أو نزّل حزمة pyRevit من زر «حزمة Revit». "
                         "تم حفظ خطة العناصر في output/plan.json لاستخدامها فورًا.")
                    os.makedirs(OUT_DIR, exist_ok=True)
                    with open(os.path.join(OUT_DIR, "plan.json"), "w", encoding="utf-8") as f:
                        json.dump(plan, f, ensure_ascii=False, indent=1)
                    set_status(agent, "error")
                    return
                out = build_in_revit(plan)
                ok, errs = self._report_results(agent, "نتيجة بناء Revit", out.get("results", []), mock=bool(out.get("mock")))
                if errs:
                    emit("review", "thinking", f"نتائج Revit · {len(errs)} عنصر فشل")
                set_status(agent, "done" if ok else "error")
            elif "asd" in path:
                from core.asd_bridge import asd_status, send_plan_to_asd, ASDNotAvailable
                st = asd_status()
                if st["state"] != "connected":
                    emit(agent, "result",
                         f"حالة ASD الآن: {st['state']} — {st['detail']} "
                         "البديل الفوري: نزّل «DXF الموديل» واستورده داخل ASD (العناصر الإنشائية على طبقاتها).")
                    set_status(agent, "error")
                    return
                out = send_plan_to_asd(plan)
                ok, errs = self._report_results(agent, "نتيجة إرسال ASD", out.get("results", []), mock=bool(out.get("mock")))
                set_status(agent, "done" if ok else "error")
            else:  # cad
                from core.autocad_bridge import autocad_status, draw_plan_in_autocad, write_dxf_fallback, AutoCADNotAvailable
                st = autocad_status()
                if st["state"] == "not_detected":
                    os.makedirs(OUT_DIR, exist_ok=True)
                    p = write_dxf_fallback(plan, os.path.join(OUT_DIR, "model_autocad.dxf"))
                    emit(agent, "result",
                         f"AutoCAD غير متصل ({st['detail']}). "
                         f"المسار البديل الحقيقي تم: كتبت DXF كامل في output/model_autocad.dxf — افتحه وحرّره في أي كاد، أو افتح AutoCAD ودوّس «ابعت لـ AutoCAD» تاني.")
                    set_status(agent, "done")
                    return
                os.makedirs(OUT_DIR,exist_ok=True)
                out = draw_plan_in_autocad(plan,os.path.join(OUT_DIR,f"ERTH-{time.time_ns()}.dwg"))
                ok, errs = self._report_results(agent, "نتيجة رسم AutoCAD", out.get("results", []), mock=False)
                if out.get("saved_dwg"):
                    publish(drawing,dwg=out["saved_dwg"])
                    emit(agent, "result", f"تم حفظ DWG: {out['saved_dwg']}")
                set_status(agent, "done" if ok else "error")
        except Exception as e:
            emit(agent, "result", f"خطأ أثناء الإرسال: {e}")
            set_status(agent, "error")

    def _export_bg(self, kind, drawing):
        set_status("survey", "working")
        try:
            plan = self._current_plan(drawing)
            folder=output_dir(drawing)
            from core.exports import EXPORTERS
            if kind == "revit_pkg":
                pj = os.path.join(folder, "plan.json")
                with open(pj, "w", encoding="utf-8") as f:
                    json.dump(plan, f, ensure_ascii=False, indent=1)
                import subprocess
                script = os.path.join(folder, "build_in_revit.py")
                r = subprocess.run([sys.executable, os.path.join(HERE, "tools", "pyrevit_gen.py"), pj, script],
                                   capture_output=True, text=True, timeout=60)
                r.check_returncode()
                import zipfile
                package = os.path.join(folder,"revit_pkg.zip")
                with zipfile.ZipFile(package,"w",zipfile.ZIP_DEFLATED) as archive:
                    archive.write(pj,"plan.json")
                    archive.write(script,"build_in_revit.py")
                publish(drawing,revit_pkg=package)
                emit("revit", "result",
                     f"حزمة Revit جاهزة في output/: plan.json ({len(plan['elements'])} عنصر) + build_in_revit.py "
                     "— نفّذ السكربت داخل Revit عبر pyRevit أو Dynamo Python. "
                     + (r.stdout.strip()[:200] if r.stdout else ""))
                set_status("survey", "done")
                return
            fname, fn = EXPORTERS[kind]
            p = fn(plan, os.path.join(folder, fname))
            outputs={kind:p}
            if kind=="stl":
                outputs["manifest"]=os.path.join(folder,"model_manifest.json")
            publish(drawing,**outputs)
            names = {"section": "السيكشن", "model": "موديل DXF", "stl": "STL ثلاثي الأبعاد", "ifc": "IFC"}
            emit("survey", "result", f"تم تصدير {names.get(kind, kind)}: output/{fname} ({os.path.getsize(p)//1024} KB) — نفس العناصر اللي اترسمت في المحاكاة بالظبط.")
            set_status("survey", "done")
        except Exception as e:
            emit("survey", "result", f"خطأ في التصدير: {e}")
            set_status("survey", "error")


def restore_bridge_history():
    for row in workspace.recent():
        owner=row["agent"]=="user"
        emit(row["agent"],"user" if owner else "bridge",row["text"],to_agent="planner" if owner else "user",tldr=row["tldr"] or "",stamp=row["stamp"] or "—")


def main():
    global LAN_TOKEN
    import secrets
    ap = argparse.ArgumentParser(description="مساحة عمل وكيل المكتب الفني (ويب محلي + موبايل أندرويد)")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--lan", action="store_true", help="تشغيل مع حماية رمز دخول لموبايل أندرويد على نفس الواي فاي")
    ap.add_argument("--token", default="", help="تحديد رمز وصول يدوي لوضع --lan")
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--bridge-port", type=int, help="منفذ محلي مستقل للنفق، يتيح واجهات الوكلاء فقط")
    args = ap.parse_args()

    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    restore_bridge_history()
    emit("system", "system", "مساحة عمل المكتب الفني جاهزة. ارفع لوحة DXF/DWG أو جرّب اللوحة التجريبية، ثم اكتب طلبك في الشات (جرّب: @survey احصر اللوحة).")

    host = "0.0.0.0" if args.lan else args.host
    is_local_bind = host in ("127.0.0.1", "localhost", "::1")
    if args.lan or args.token or not is_local_bind:
        tok_file = os.path.join(HERE, ".access_token")
        tok = (args.token or os.environ.get("ERTH_ACCESS_TOKEN") or "").strip()
        if not tok and os.path.exists(tok_file):
            try:
                tok = open(tok_file, encoding="utf-8").read().strip()
            except Exception:
                tok = ""
        if not tok:
            tok = secrets.token_urlsafe(18)
            try:
                with open(tok_file, "w", encoding="utf-8") as f:
                    f.write(tok + "\n")
                os.chmod(tok_file, 0o600)
            except Exception:
                pass
        LAN_TOKEN = tok

    server = ThreadingHTTPServer((host, args.port), Handler)
    if args.bridge_port:
        bridge_server = ThreadingHTTPServer(("127.0.0.1", args.bridge_port), Handler)
        bridge_server.agents_only = True
        threading.Thread(target=bridge_server.serve_forever, daemon=True).start()
    local_url = f"http://127.0.0.1:{args.port}/"
    print(f"مساحة العمل شغالة على الكمبيوتر: {local_url}")
    if LAN_TOKEN:
        lan_ip = _get_lan_ip()
        print("==================================================")
        print("وضع الموبايل (LAN / Wi-Fi) مفعّل مع حماية برمز دخول:")
        print("  استخدم رمز الشبكة المحدد عند التشغيل أو المخزّن في .access_token")
        print(f"  افتح الرابط ده على موبايلك الأندرويد (نفس الواي فاي):")
        print(f"  http://{lan_ip}:{args.port}/")
        print("==================================================")
    print("لإيقاف الخادم: Ctrl+C")
    if not args.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(local_url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nتم الإيقاف.")


if __name__ == "__main__":
    main()
