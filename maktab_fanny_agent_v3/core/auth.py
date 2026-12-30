# -*- coding: utf-8 -*-
"""
نظام الدخول الحقيقي لتطبيق ERTH (بدون أي دخول وهمي أو Demo):
1) المتابعة بالبريد الإلكتروني:
   - يولّد كود تحقق من 6 أرقام + رابط سحري (Magic Link) محفوظَين كـ SHA-256 hash لمدة 10 دقائق.
   - لو إعدادات SMTP مضبوطة في .env يُرسل البريد فعليًا عبر smtplib.
   - لو SMTP غير مضبوط، يُصرّح بوضوح أن الإرسال الفعلي غير مفعّل ويعرض وضع التحقق المحلي
     (local_code) لتجربة الدخول على جهاز المستخدم بدون ادّعاء إرسال بريد خارجي.
2) المتابعة باستخدام Google:
   - يعتمد على GOOGLE_CLIENT_ID و GOOGLE_CLIENT_SECRET في ملف .env.
   - عند توفرهما يطلق تدفق OAuth 2.0 الحقيقي مع state للحماية من CSRF.
   - عند غيابهما يعيد خطوات إعداد واضحة بالعربية والإنجليزية بدلاً من أي دخول وهمي.
"""
import hashlib
import json
import os
import re
import secrets
import smtplib
import threading
import time
import urllib.parse
import urllib.request
from email.message import EmailMessage

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SESSIONS_FILE = os.path.join(HERE, ".erth_sessions.json")
ENV_FILE = os.path.join(HERE, ".env")

LOCK = threading.Lock()
PENDING_EMAIL = {}   # email -> {code_hash, magic_hash, expires, attempts}
MAGIC_INDEX = {}     # magic_hash -> email
OAUTH_STATES = {}    # state -> created_ts
SESSIONS = {}        # session_token -> {user, created, expires}

SESSION_TTL = 60 * 60 * 24 * 30  # 30 يوم
CODE_TTL = 60 * 10               # 10 دقائق
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _load_env_map():
    env = dict(os.environ)
    if os.path.exists(ENV_FILE):
        try:
            with open(ENV_FILE, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    k, v = line.split("=", 1)
                    k = k.strip()
                    v = v.strip().strip('"').strip("'")
                    if k and (k not in env or not env[k]):
                        env[k] = v
        except Exception:
            pass
    return env


def _sha256(val):
    return hashlib.sha256(str(val).encode("utf-8")).hexdigest()


def _load_sessions():
    global SESSIONS
    if not os.path.exists(SESSIONS_FILE):
        return
    try:
        with open(SESSIONS_FILE, encoding="utf-8") as f:
            data = json.load(f)
        now = time.time()
        SESSIONS = {(k if k.startswith("sha256:") else "sha256:"+_sha256(k)): v
                    for k,v in data.items() if v.get("expires",0)>now}
        if any(not k.startswith("sha256:") for k in data):
            _save_sessions()
    except Exception:
        SESSIONS = {}


def _save_sessions():
    try:
        with open(SESSIONS_FILE, "w", encoding="utf-8") as f:
            json.dump(SESSIONS, f, ensure_ascii=False, indent=1)
    except Exception:
        pass


_load_sessions()


def create_session(email, name="", provider="email", picture=""):
    token = secrets.token_urlsafe(32)
    now = time.time()
    user = {
        "email": email,
        "name": name or email.split("@")[0],
        "provider": provider,
        "picture": picture,
    }
    with LOCK:
        SESSIONS["sha256:"+_sha256(token)] = {"user": user, "created": now, "expires": now + SESSION_TTL}
        _save_sessions()
    return token, user


def get_session(token):
    if not token:
        return None
    token = "sha256:"+_sha256(token)
    with LOCK:
        rec = SESSIONS.get(token)
        if not rec:
            return None
        if time.time() > rec.get("expires", 0):
            SESSIONS.pop(token, None)
            _save_sessions()
            return None
        return dict(rec["user"])


def revoke_session(token):
    token = "sha256:"+_sha256(token)
    if not token:
        return
    with LOCK:
        if token in SESSIONS:
            SESSIONS.pop(token, None)
            _save_sessions()


def extract_session_token(headers):
    cookie = headers.get("Cookie") or ""
    for part in cookie.split(";"):
        part = part.strip()
        if part.startswith("erth_session="):
            return part.split("=", 1)[1].strip()
    hdr = headers.get("X-Erth-Session") or ""
    return hdr.strip()


def _smtp_config():
    env = _load_env_map()
    host = (env.get("SMTP_HOST") or "").strip()
    port = int((env.get("SMTP_PORT") or "587").strip() or "587")
    user = (env.get("SMTP_USER") or "").strip()
    password = (env.get("SMTP_PASS") or "").strip()
    sender = (env.get("SMTP_FROM") or user or "").strip()
    return {"host": host, "port": port, "user": user, "pass": password, "from": sender}


def request_email_login(email, base_url):
    email = (email or "").strip().lower()
    if not EMAIL_RE.match(email):
        return {"ok": False, "error": "يرجى إدخال بريد إلكتروني صحيح."}

    code = f"{secrets.randbelow(1000000):06d}"
    magic_token = secrets.token_urlsafe(24)
    magic_link = f"{base_url.rstrip('/')}/api/auth/magic?token={urllib.parse.quote(magic_token)}"
    code_hash = _sha256(f"{email}:{code}")
    magic_hash = _sha256(magic_token)

    smtp = _smtp_config()
    with LOCK:
        previous = PENDING_EMAIL.get(email)
        if previous:
            MAGIC_INDEX.pop(previous["magic_hash"],None)
        PENDING_EMAIL[email] = {
            "local": not (smtp["host"] and smtp["from"]),
            "code_hash": code_hash,
            "magic_hash": magic_hash,
            "expires": time.time() + CODE_TTL,
            "attempts": 0,
        }
        MAGIC_INDEX[magic_hash] = email

    if smtp["host"] and smtp["from"]:
        try:
            msg = EmailMessage()
            msg["Subject"] = "رمز الدخول إلى ERTH"
            msg["From"] = smtp["from"]
            msg["To"] = email
            msg.set_content(
                f"رمز التحقق الخاص بك للدخول إلى ERTH هو: {code}\n"
                f"صالح لمدة 10 دقائق.\n\n"
                f"أو افتح الرابط السحري مباشرة:\n{magic_link}\n"
            )
            with smtplib.SMTP(smtp["host"], smtp["port"], timeout=15) as server:
                server.starttls()
                if smtp["user"] and smtp["pass"]:
                    server.login(smtp["user"], smtp["pass"])
                server.send_message(msg)
            return {
                "ok": True,
                "smtp_sent": True,
                "email": email,
                "expires_in": CODE_TTL,
                "message": "تم إرسال رمز التحقق (6 أرقام) والرابط السحري إلى بريدك الإلكتروني.",
            }
        except Exception as e:
            return {
                "ok": False,
                "smtp_sent": False,
                "error": "فشل إرسال البريد عبر SMTP. تحقق من إعدادات SMTP في ملف .env.",
            }

    # وضع محلي صادق: لا يوجد SMTP مضبوط في .env — لا ندّعي إرسال بريد عبر الإنترنت
    return {
        "ok": True,
        "smtp_sent": False,
        "local_mode": True,
        "email": email,
        "expires_in": CODE_TTL,
        "local_code": code,
        "magic_link": magic_link,
        "message": (
            "خادم SMTP غير مضبوط في ملف .env بعد — لذلك لم يتم إرسال بريد عبر الإنترنت. "
            "للتحقق المحلي المباشر على هذا الجهاز استخدم الكود المعروض أدناه."
        ),
    }


def verify_email_code(email, code):
    email = (email or "").strip().lower()
    code = (code or "").strip()
    if not email or not code:
        return {"ok": False, "error": "البريد الإلكتروني وكود التحقق مطلوبان."}
    with LOCK:
        rec = PENDING_EMAIL.get(email)
        if not rec:
            return {"ok": False, "error": "لا يوجد طلب دخول نشط لهذا البريد. اطلب كودًا جديدًا."}
        if time.time() > rec["expires"]:
            PENDING_EMAIL.pop(email, None)
            MAGIC_INDEX.pop(rec["magic_hash"], None)
            return {"ok": False, "error": "انتهت صلاحية الكود. اطلب كودًا جديدًا."}
        rec["attempts"] += 1
        if rec["attempts"] > 6:
            PENDING_EMAIL.pop(email, None)
            MAGIC_INDEX.pop(rec["magic_hash"], None)
            return {"ok": False, "error": "تم تجاوز عدد المحاولات المسموح. اطلب كودًا جديدًا."}
        if _sha256(f"{email}:{code}") != rec["code_hash"]:
            return {"ok": False, "error": "رمز التحقق غير صحيح."}
        PENDING_EMAIL.pop(email, None)
        MAGIC_INDEX.pop(rec["magic_hash"], None)
    token, user = create_session(email, provider="local" if rec.get("local") else "email")
    return {"ok": True, "token": token, "user": user}


def verify_magic_token(magic_token):
    if not magic_token:
        return {"ok": False, "error": "الرابط غير صالح."}
    mh = _sha256(magic_token)
    with LOCK:
        email = MAGIC_INDEX.pop(mh, None)
        if not email:
            return {"ok": False, "error": "الرابط السحري غير صالح أو استُخدم من قبل."}
        rec = PENDING_EMAIL.get(email)
        if not rec or rec["magic_hash"] != mh or time.time() > rec["expires"]:
            return {"ok": False, "error": "انتهت صلاحية الرابط السحري."}
        PENDING_EMAIL.pop(email,None)
    token, user = create_session(email, provider="local" if rec.get("local") else "email")
    return {"ok": True, "token": token, "user": user}


def google_oauth_status(base_url=""):
    env = _load_env_map()
    cid = (env.get("GOOGLE_CLIENT_ID") or "").strip()
    csec = (env.get("GOOGLE_CLIENT_SECRET") or "").strip()
    redirect_uri = (env.get("GOOGLE_REDIRECT_URI") or f"{base_url.rstrip('/')}/api/auth/google/callback").strip()
    missing = []
    if not cid:
        missing.append("GOOGLE_CLIENT_ID")
    if not csec:
        missing.append("GOOGLE_CLIENT_SECRET")
    configured = len(missing) == 0
    return {
        "ok": True,
        "configured": configured,
        "missing": missing,
        "redirect_uri": redirect_uri,
        "setup_steps_ar": [
            "افتح Google Cloud Console → APIs & Services → Credentials.",
            "أنشئ OAuth 2.0 Client ID من نوع Web application.",
            f"أضف رابط إعادة التوجيه المصرّح به: {redirect_uri}",
            "ضع GOOGLE_CLIENT_ID و GOOGLE_CLIENT_SECRET في ملف .env داخل مجلد التطبيق ثم أعد تشغيل الخادم.",
        ],
        "setup_steps_en": [
            "Open Google Cloud Console → APIs & Services → Credentials.",
            "Create an OAuth 2.0 Client ID of type Web application.",
            f"Add authorized redirect URI: {redirect_uri}",
            "Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in .env and restart the server.",
        ],
    }


def google_auth_url(base_url):
    env = _load_env_map()
    cid = (env.get("GOOGLE_CLIENT_ID") or "").strip()
    csec = (env.get("GOOGLE_CLIENT_SECRET") or "").strip()
    if not cid or not csec:
        return None, google_oauth_status(base_url)
    redirect_uri = (env.get("GOOGLE_REDIRECT_URI") or f"{base_url.rstrip('/')}/api/auth/google/callback").strip()
    state = secrets.token_urlsafe(24)
    with LOCK:
        OAUTH_STATES[state] = time.time()
    params = {
        "client_id": cid,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "access_type": "online",
        "prompt": "select_account",
    }
    url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(params)
    return url, {"configured": True, "redirect_uri": redirect_uri}


def google_exchange_code(code, state, base_url):
    with LOCK:
        created = OAUTH_STATES.pop(state, None)
    if not created or (time.time() - created) > 600:
        return {"ok": False, "error": "جلسة Google OAuth غير صالحة أو منتهية (state mismatch)."}
    env = _load_env_map()
    cid = (env.get("GOOGLE_CLIENT_ID") or "").strip()
    csec = (env.get("GOOGLE_CLIENT_SECRET") or "").strip()
    redirect_uri = (env.get("GOOGLE_REDIRECT_URI") or f"{base_url.rstrip('/')}/api/auth/google/callback").strip()
    if not cid or not csec:
        return {"ok": False, "error": "إعدادات GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET غير موجودة في .env."}
    data = urllib.parse.urlencode({
        "code": code,
        "client_id": cid,
        "client_secret": csec,
        "redirect_uri": redirect_uri,
        "grant_type": "authorization_code",
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://oauth2.googleapis.com/token",
        data=data,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        tok = json.loads(resp.read().decode("utf-8"))
    access_token = tok.get("access_token")
    if not access_token:
        return {"ok": False, "error": "لم يُرجع Google رمز access_token."}
    ureq = urllib.request.Request(
        "https://openidconnect.googleapis.com/v1/userinfo",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    with urllib.request.urlopen(ureq, timeout=20) as resp:
        info = json.loads(resp.read().decode("utf-8"))
    email = info.get("email") or ""
    if not email:
        return {"ok": False, "error": "تعذّر الحصول على البريد الإلكتروني من Google."}
    token, user = create_session(
        email=email,
        name=info.get("name") or email.split("@")[0],
        provider="google",
        picture=info.get("picture") or "",
    )
    return {"ok": True, "token": token, "user": user}


def mail_desktop(user, url):
    smtp = _smtp_config()
    if not smtp["host"] or not smtp["from"]:
        raise ValueError("لم يُرسل بريد. اضبط SMTP_HOST وSMTP_PORT وSMTP_USER وSMTP_PASS وSMTP_FROM في .env")
    if not user:
        raise ValueError("سجل دخولك بالبريد أولًا")
    msg = EmailMessage()
    msg["Subject"] = "ERTH Desktop"
    msg["From"],msg["To"] = smtp["from"],user["email"]
    msg.set_content("افتح الرابط من كمبيوتر على الشبكة نفسها\n"+url)
    with smtplib.SMTP(smtp["host"],smtp["port"],timeout=15) as server:
        server.starttls()
        if smtp["user"]:
            server.login(smtp["user"],smtp["pass"])
        server.send_message(msg)
    return {"message":"تم إرسال الرابط إلى بريدك"}
