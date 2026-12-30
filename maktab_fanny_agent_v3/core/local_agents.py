# -*- coding: utf-8 -*-
"""وكلاء محليون على الجهاز (CLI) ووكلاء سحابيون (Pachat Bridge / Webhook).
الكشف حقيقي من PATH — لو مش مثبتين بيظهروا كـ«غير مثبت على الجهاز» بصراحة.
"""
import json
import shutil
import subprocess
import urllib.request

# (id, الاسم الظاهر, أمر CLI, وسائط الطباعة غير التفاعلية, ملاحظة)
CLI_AGENTS = [
    ("claude_code", "Claude Code", "claude", ["-p"], "وكيل برمجة محلي عبر CLI"),
    ("codex_cli", "Codex CLI", "codex", ["exec"], "وكيل برمجة محلي عبر CLI"),
]

# خدمات ووكلاء سحابيين (تُربط عبر جسر Pachat أو Webhook أو عبر API مكافئ)
CLOUD_ONLY = [
    ("muse", "Muse", "يتصل عبر جسر Pachat المحلي أو Webhook — يحتفظ بهويته وذاكرته"),
    ("instinct", "Instinct", "يتصل عبر جسر Pachat المحلي أو Webhook — يحتفظ بهويته وذاكرته"),
    ("hyv", "hyv.", "يتصل عبر جسر Pachat المحلي أو Webhook"),
    ("cue", "Cue", "يتصل عبر جسر Pachat المحلي أو Webhook"),
    ("manus", "Manus", "يتصل عبر جسر Pachat المحلي أو Webhook"),
    ("grok_ext", "Grok Agent", "يتصل عبر جسر Pachat أو عبر xAI API من تبويب الربط والنماذج"),
]


def detect_cli_agents():
    """يرجع قائمة بحالة كل وكيل CLI: مثبت/لا + المسار."""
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
        })
    return out


def run_cli_agent(agent_id, prompt, timeout=300):
    """يشغّل وكيل CLI مرة واحدة (غير تفاعلي) ويرجع مخرجاته."""
    for aid, label, cmd, args, _note in CLI_AGENTS:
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
            if r.returncode != 0 and not text:
                raise RuntimeError(f"{label}: خرج بكود {r.returncode} من غير مخرجات.")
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
