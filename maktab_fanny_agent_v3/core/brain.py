# -*- coding: utf-8 -*-
"""عقل محلي اختياري عبر Ollama — يشتغل بالكامل على جهازك من غير إنترنت.
لو مش مفعّل أو Ollama مش شغال، البرنامج بيكمل بالحصر الهندسي المباشر."""
import json, urllib.request


def ollama_available(cfg):
    o = cfg.get("ollama", {})
    if not o.get("enabled"):
        return False
    try:
        with urllib.request.urlopen(o.get("url", "http://127.0.0.1:11434") + "/api/tags", timeout=3) as r:
            return r.status == 200
    except Exception:
        return False


def ask_local(cfg, prompt, timeout=120):
    o = cfg.get("ollama", {})
    body = json.dumps({
        "model": o.get("model", "qwen2.5:7b"),
        "prompt": prompt,
        "stream": False,
    }).encode("utf-8")
    req = urllib.request.Request(
        o.get("url", "http://127.0.0.1:11434") + "/api/generate",
        data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8")).get("response", "").strip()
