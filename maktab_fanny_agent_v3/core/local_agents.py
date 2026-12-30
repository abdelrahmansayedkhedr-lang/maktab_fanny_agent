# -*- coding: utf-8 -*-
"""وكلاء محليون على الجهاز (16 وكيل CLI/تطبيق) ووكلاء سحابيون (12 وكيل عبر جسر ERTH).
الكشف حقيقي من PATH — لو مش مثبتين بيظهروا كـ«غير مثبّت» بصراحة.
"""
import json
import shutil
import subprocess
import urllib.request

# 16 وكيل كمبيوتر محلي (بنفس ترتيب شاشة ERTH: أول 4 ظاهرين + 12 بعد «المزيد ▾»)
CLI_AGENTS = [
    ("codex_cli",        "Codex",            "codex",       ["exec"],   "وكيل برمجة محلي عبر CLI"),
    ("workbuddy",        "WorkBuddy",        "workbuddy",   [],         "رفيق سطح مكتب محلي"),
    ("deepseek_harness", "DeepSeek Harness", "deepseek",    [],         "حزمة DeepSeek المحلية"),
    ("doubao_work",      "Doubao Work",      "doubao",      [],         "وكيل Doubao لسطح المكتب"),
    ("claude_code",      "Claude Code",      "claude",      ["-p"],     "وكيل برمجة محلي عبر CLI"),
    ("antigravity",      "Antigravity",      "antigravity", [],         "بيئة وكلاء محلية"),
    ("hermes",           "Hermes",           "hermes",      [],         "وكيل Hermes المحلي"),
    ("opencode",         "OpenCode",         "opencode",    [],         "وكيل OpenCode عبر CLI"),
    ("cursor",           "Cursor",           "cursor",      [],         "محرر Cursor المحلي"),
    ("windsurf",         "Windsurf",         "windsurf",    [],         "محرر Windsurf المحلي"),
    ("aider",            "Aider",            "aider",       [],         "وكيل برمجة Aider عبر CLI"),
    ("gemini_cli",       "Gemini CLI",       "gemini",      ["-p"],     "وكيل Gemini عبر CLI"),
    ("ollama_cli",       "Ollama",           "ollama",      ["run"],    "تشغيل نماذج محلية عبر Ollama"),
    ("cline",            "Cline",            "cline",       [],         "وكيل Cline المحلي"),
    ("goose",            "Goose",            "goose",       [],         "وكيل Goose عبر CLI"),
    ("dumate",           "DuMate",           "dumate",      [],         "رفيق DuMate لسطح المكتب"),
]

# 12 وكيل سحابي (بنفس ترتيب شاشة ERTH: أول 4 ظاهرين + 8 بعد «المزيد ▾»)
CLOUD_ONLY = [
    ("muse",             "Muse",           "سحابة — ربط مباشر عبر جسر ERTH أو Webhook"),
    ("instinct",         "Instinct",       "سحابة — ربط مباشر عبر جسر ERTH أو Webhook"),
    ("manus",            "Manus",          "سحابة — ربط مباشر عبر جسر ERTH أو Webhook"),
    ("manus_cue",        "Manus Cue",      "سحابة — ربط مباشر عبر جسر ERTH أو Webhook"),
    ("grok_bot",         "Grok Bot",       "سحابة — ربط مباشر عبر جسر ERTH أو xAI API"),
    ("qwen_agent",       "Qwen Agent",     "سحابة — ربط مباشر عبر جسر ERTH أو Webhook"),
    ("hyv",              "hyv.",           "سحابة — ربط مباشر عبر جسر ERTH أو Webhook"),
    ("perplexity_agent", "Perplexity",     "سحابة — ربط مباشر عبر جسر ERTH أو Webhook"),
    ("chatgpt_agent",    "ChatGPT Agent",  "سحابة — ربط مباشر عبر جسر ERTH أو Webhook"),
    ("claude_cloud",     "Claude Cloud",   "سحابة — ربط مباشر عبر جسر ERTH أو Webhook"),
    ("gemini_cloud",     "Gemini Live",    "سحابة — ربط مباشر عبر جسر ERTH أو Gemini API"),
    ("aily",             "Aily",           "سحابة — ربط مباشر عبر جسر ERTH أو Webhook"),
]

CLOUD_COLORS = {
    "muse": "#6366F1",
    "instinct": "#334155",
    "manus": "#EA580C",
    "manus_cue": "#0284C7",
    "grok_bot": "#18181B",
    "qwen_agent": "#7C3AED",
    "hyv": "#059669",
    "perplexity_agent": "#0891B2",
    "chatgpt_agent": "#10A37F",
    "claude_cloud": "#D97706",
    "gemini_cloud": "#2563EB",
    "aily": "#EC4899",
}

LOCAL_COLORS = {
    "codex_cli": "#10B981",
    "workbuddy": "#8B5CF6",
    "deepseek_harness": "#2563EB",
    "doubao_work": "#EC4899",
    "claude_code": "#D97706",
    "antigravity": "#0EA5E9",
    "hermes": "#14B8A6",
    "opencode": "#64748B",
    "cursor": "#1E293B",
    "windsurf": "#06B6D4",
    "aider": "#22C55E",
    "gemini_cli": "#3B82F6",
    "ollama_cli": "#475569",
    "cline": "#A855F7",
    "goose": "#F97316",
    "dumate": "#F43F5E",
}


def detect_cli_agents():
    """يرجع قائمة بحالة كل وكيل CLI محلي: مثبّت / غير مثبّت + المسار الحقيقي من PATH."""
    out = []
    for aid, label, cmd, _args, note in CLI_AGENTS:
        path = shutil.which(cmd)
        out.append({
            "id": aid,
            "label": label,
            "cmd": cmd,
            "installed": bool(path),
            "path": path or "",
            "note": note,
            "color": LOCAL_COLORS.get(aid, "#475569"),
            "connection_label": "على كمبيوترك — ربط محلي",
            "status_label": "مثبّت" if path else "غير مثبّت",
        })
    return out


def get_cloud_catalog():
    """يرجع قائمة الوكلاء السحابيين الـ12 مع وسم طريقة الربط."""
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
    """يشغّل وكيل CLI مرة واحدة (غير تفاعلي) ويرجع مخرجاته أو خطأ صريحًا بدون ابتلاع الأخطاء."""
    for aid, label, cmd, args, _note in CLI_AGENTS:
        if aid == agent_id:
            path = shutil.which(cmd)
            if not path:
                raise RuntimeError(f"{label} غير مثبّت على هذا الجهاز (الأمر '{cmd}' غير موجود في PATH).")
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
