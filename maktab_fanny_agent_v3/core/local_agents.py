# -*- coding: utf-8 -*-
"""الكتالوج الموحّد للوكلاء في ERTH (يغذي شاشة «ربط أول وكيل» والروستر معًا):
- 12 وكيلًا سحابيًا (أول 4 ظاهرين افتراضيًا + 8 بعد «المزيد»)
- 16 وكيلًا محليًا على الكمبيوتر (أول 8 ظاهرين افتراضيًا + 8 بعد «المزيد»)
الكشف حقيقي من PATH عبر shutil.which — بدون أي حالة «متصل» وهمية.
"""
import json
import shutil
import subprocess
import urllib.request

# 12 وكيلًا سحابيًا بالترتيب والحروف المطلوبة حرفيًا
CLOUD_ONLY = [
    ("muse",         "Muse",         "سحابة — ربط مباشر عبر جسر ERTH أو Webhook"),
    ("instinct",     "Instinct",     "سحابة — ربط مباشر عبر جسر ERTH أو Webhook"),
    ("manus",        "Manus",        "سحابة — ربط مباشر عبر جسر ERTH أو Webhook"),
    ("manus_cue",    "Manus Cue",    "سحابة — ربط مباشر عبر جسر ERTH أو Webhook"),
    ("grok_bot",     "Grok Bot",     "سحابة — ربط مباشر عبر جسر ERTH أو Webhook"),
    ("qwen_go",      "Qwen Go!",     "سحابة — ربط مباشر عبر جسر ERTH أو Webhook"),
    ("chatgpt_dots", "ChatGPT Dots", "سحابة — ربط مباشر عبر جسر ERTH أو Webhook"),
    ("wabi",         "Wabi",         "سحابة — ربط مباشر عبر جسر ERTH أو Webhook"),
    ("gemini_agent", "Gemini Agent", "سحابة — ربط مباشر عبر جسر ERTH أو Gemini API"),
    ("pickle",       "Pickle",       "سحابة — ربط مباشر عبر جسر ERTH أو Webhook"),
    ("lingguang",    "LingGuang",    "سحابة — ربط مباشر عبر جسر ERTH أو Webhook"),
    ("aily",         "Aily",         "سحابة — ربط مباشر عبر جسر ERTH أو Webhook"),
]

# 16 وكيلًا محليًا على الكمبيوتر بالترتيب والحروف المطلوبة حرفيًا
# (id, label, cmd, args, note, install_steps_ar)
CLI_AGENTS = [
    ("codex",       "Codex",            "codex",       ["exec"], "وكيل برمجة محلي عبر CLI",
     "ثبّت Codex CLI (مثلاً: npm install -g @openai/codex) ثم تأكد من وجود الأمر codex في PATH، أو اربطه كرفيق سطح مكتب عبر جسر ERTH."),
    ("workbuddy",   "WorkBuddy",        "workbuddy",   [],       "رفيق سطح مكتب محلي",
     "ثبّت تطبيق WorkBuddy على جهازك وأضف أمر workbuddy إلى PATH، أو اربطه عبر جسر ERTH المحلي لسطح المكتب."),
    ("deepseek",    "DeepSeek Harness", "deepseek",    [],       "حزمة DeepSeek المحلية",
     "ثبّت أداة DeepSeek Harness محليًا وتأكد من وجود الأمر deepseek في PATH، أو اربطه عبر جسر ERTH المحلي."),
    ("doubao",      "Doubao Work",      "doubao",      [],       "وكيل Doubao لسطح المكتب",
     "ثبّت تطبيق Doubao Work وأضف أمر doubao إلى PATH، أو اربطه عبر جسر ERTH المحلي لسطح المكتب."),
    ("antigravity", "Antigravity",      "antigravity", [],       "بيئة وكلاء Antigravity المحلية",
     "ثبّت Antigravity وتأكد من توفر الأمر antigravity في PATH، أو اربطه عبر جسر ERTH المحلي لسطح المكتب."),
    ("claude",      "Claude Code",      "claude",      ["-p"],   "وكيل برمجة Claude Code عبر CLI",
     "ثبّت Claude Code (npm install -g @anthropic-ai/claude-code) وسجّل الدخول ثم تأكد من وجود claude في PATH."),
    ("trae",        "Trae",             "trae",        [],       "بيئة التطوير Trae المحلية",
     "ثبّت محرر Trae وفعّل الأمر trae في PATH، أو اربطه عبر جسر ERTH المحلي لسطح المكتب."),
    ("hermes",      "Hermes",           "hermes",      [],       "وكيل Hermes المحلي",
     "ثبّت Hermes وتأكد من توفر الأمر hermes في PATH، أو اربطه عبر جسر ERTH المحلي."),
    ("kimi",        "Kimi Code",        "kimi",        [],       "وكيل Kimi Code المحلي",
     "ثبّت Kimi Code CLI وتأكد من توفر الأمر kimi في PATH، أو اربطه عبر جسر ERTH المحلي."),
    ("opencode",    "OpenCode",         "opencode",    [],       "وكيل OpenCode عبر CLI",
     "ثبّت OpenCode CLI (npm install -g opencode-ai أو حسب توثيقه) وتأكد من وجود الأمر opencode في PATH."),
    ("qoder",       "Qoder",            "qoder",       [],       "وكيل Qoder المحلي",
     "ثبّت تطبيق Qoder وأضف الأمر qoder إلى PATH، أو اربطه عبر جسر ERTH المحلي لسطح المكتب."),
    ("cursor",      "Cursor",           "cursor",      [],       "محرر Cursor المحلي",
     "ثبّت Cursor وفعّل Shell Command: Install 'cursor' command in PATH، أو اربطه عبر جسر ERTH المحلي."),
    ("openclaw",    "OpenClaw",         "openclaw",    [],       "وكيل OpenClaw المحلي",
     "ثبّت OpenClaw وتأكد من توفر الأمر openclaw في PATH، أو اربطه عبر جسر ERTH المحلي لسطح المكتب."),
    ("zcode",       "ZCode",            "zcode",       [],       "وكيل ZCode المحلي",
     "ثبّت ZCode وتأكد من توفر الأمر zcode في PATH، أو اربطه عبر جسر ERTH المحلي لسطح المكتب."),
    ("pi",          "Pi",               "pi",          [],       "وكيل Pi المحلي",
     "ثبّت Pi وتأكد من توفر الأمر pi في PATH، أو اربطه عبر جسر ERTH المحلي لسطح المكتب."),
    ("dumate",      "DuMate",           "dumate",      [],       "رفيق DuMate لسطح المكتب",
     "ثبّت تطبيق DuMate وأضف الأمر dumate إلى PATH، أو اربطه عبر جسر ERTH المحلي لسطح المكتب."),
]

CLOUD_COLLAPSED_COUNT = 4
LOCAL_COLLAPSED_COUNT = 8

CLOUD_COLORS = {
    "muse": "#6366F1",
    "instinct": "#334155",
    "manus": "#EA580C",
    "manus_cue": "#0284C7",
    "grok_bot": "#18181B",
    "qwen_go": "#7C3AED",
    "chatgpt_dots": "#10A37F",
    "wabi": "#0D9488",
    "gemini_agent": "#2563EB",
    "pickle": "#65A30D",
    "lingguang": "#D97706",
    "aily": "#EC4899",
}

LOCAL_COLORS = {
    "codex": "#10B981",
    "workbuddy": "#8B5CF6",
    "deepseek": "#2563EB",
    "doubao": "#EC4899",
    "antigravity": "#0EA5E9",
    "claude": "#D97706",
    "trae": "#14B8A6",
    "hermes": "#6366F1",
    "kimi": "#0284C7",
    "opencode": "#64748B",
    "qoder": "#9333EA",
    "cursor": "#1E293B",
    "openclaw": "#EF4444",
    "zcode": "#0891B2",
    "pi": "#F59E0B",
    "dumate": "#F43F5E",
}


def detect_cli_agents():
    """يرجع قائمة بحالة كل وكيل محلي من الـ16: مثبّت / غير مثبت على هذا الجهاز + المسار الحقيقي."""
    out = []
    for aid, label, cmd, _args, note, install_steps in CLI_AGENTS:
        path = shutil.which(cmd)
        out.append({
            "id": aid,
            "label": label,
            "cmd": cmd,
            "installed": bool(path),
            "path": path or "",
            "note": note,
            "install_steps_ar": install_steps,
            "color": LOCAL_COLORS.get(aid, "#475569"),
            "connection_label": "على كمبيوترك — ربط محلي",
            "status_label": "مثبّت" if path else "غير مثبت على هذا الجهاز",
        })
    return out


def get_cloud_catalog():
    """يرجع قائمة الوكلاء السحابيين الـ12 بالترتيب الدقيق."""
    out = []
    for cid, label, note in CLOUD_ONLY:
        out.append({
            "id": cid,
            "label": label,
            "note": note,
            "color": CLOUD_COLORS.get(cid, "#6366F1"),
            "connection_label": "سحابة — ربط مباشر هنا",
        })
    return out


def run_cli_agent(agent_id, prompt, timeout=300):
    """يشغّل وكيل CLI محلي مرة واحدة ويعيد مخرجاته أو خطأ صريحًا بدون ابتلاع الأخطاء."""
    for aid, label, cmd, args, _note, _steps in CLI_AGENTS:
        if aid == agent_id:
            path = shutil.which(cmd)
            if not path:
                raise RuntimeError(f"{label} غير مثبت على هذا الجهاز (الأمر '{cmd}' غير موجود في PATH).")
            try:
                r = subprocess.run(
                    [path] + args + [prompt],
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                    encoding="utf-8",
                    errors="replace",
                )
            except subprocess.TimeoutExpired:
                raise RuntimeError(f"{label}: انتهت المهلة الزمنية ({timeout} ثانية).")
            text = (r.stdout or "").strip() or (r.stderr or "").strip()
            if r.returncode != 0:
                raise RuntimeError(f"{label}: خرج بكود {r.returncode}. {text[:600]}".strip())
            return text
    raise RuntimeError(f"وكيل CLI غير معروف: {agent_id}")


def call_webhook_agent(webhook_url, payload, timeout=45):
    """يرسل رسالة لوكيل خارجي مربوط عبر Webhook HTTP/HTTPS ويعيد رده."""
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        webhook_url,
        data=data,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read().decode("utf-8", "ignore")
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, dict):
            return str(parsed.get("reply") or parsed.get("text") or parsed.get("message") or raw)
        return str(parsed)
    except Exception:
        return raw[:3000]
