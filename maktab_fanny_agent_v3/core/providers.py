# -*- coding: utf-8 -*-
"""مزودات النماذج (Multi-Provider + Per-Agent Routing):
كل مزود بيقدّم واجهة موحدة chat(messages, system=None) -> text.
المفاتيح تُقرأ وتُحفظ في ملف .env محلي على جهاز المستخدم فقط ولا تُطبع أو تُرجَع كاملةً عبر HTTP.
المزودات المدعومة:
  - gemini        : Google Gemini
  - openrouter    : OpenRouter (Claude, GPT, Grok, DeepSeek, Llama, Qwen...)
  - openai        : OpenAI API
  - anthropic     : Anthropic Claude API
  - groq          : Groq (سريع جدًا)
  - deepseek      : DeepSeek API
  - grok          : xAI Grok API
  - freellm       : FreeLLM أو أي بوابة OpenAI-compatible
  - openai_compat : أي نقطة OpenAI-compatible مخصصة
  - ollama        : محلي على الجهاز (من غير مفتاح)
  - stub          : مزود اختبار محلي (تجريبي فقط)
"""
import json
import os
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_PATH = os.path.join(HERE, ".env")
ASSIGN_PATH = os.path.join(HERE, "agent_assignments.json")


PROVIDER_CATALOG = [
    {
        "id": "gemini",
        "label": "Google Gemini",
        "kind": "native",
        "key_env": "GEMINI_API_KEY",
        "model_env": "GEMINI_MODEL",
        "base_env": "",
        "default_base": "https://generativelanguage.googleapis.com",
        "default_model": "gemini-2.0-flash",
        "note": "ممتاز للسرعة والتكلفة المجانية في AI Studio",
    },
    {
        "id": "openrouter",
        "label": "OpenRouter (200+ نموذج)",
        "kind": "openai_compat",
        "key_env": "OPENROUTER_API_KEY",
        "model_env": "OPENROUTER_MODEL",
        "base_env": "OPENROUTER_BASE_URL",
        "default_base": "https://openrouter.ai/api/v1",
        "default_model": "anthropic/claude-3.5-sonnet",
        "note": "بوابة واحدة تربط Claude وGPT وGrok وDeepSeek وGemini وLlama",
    },
    {
        "id": "openai",
        "label": "OpenAI (GPT)",
        "kind": "openai_compat",
        "key_env": "OPENAI_API_KEY",
        "model_env": "OPENAI_MODEL",
        "base_env": "OPENAI_BASE_URL",
        "default_base": "https://api.openai.com/v1",
        "default_model": "gpt-4o-mini",
        "note": "ربط مباشر مع OpenAI API",
    },
    {
        "id": "anthropic",
        "label": "Anthropic (Claude)",
        "kind": "anthropic",
        "key_env": "ANTHROPIC_API_KEY",
        "model_env": "ANTHROPIC_MODEL",
        "base_env": "ANTHROPIC_BASE_URL",
        "default_base": "https://api.anthropic.com",
        "default_model": "claude-3-5-sonnet-20241022",
        "note": "ربط مباشر مع Claude API",
    },
    {
        "id": "grok",
        "label": "xAI (Grok)",
        "kind": "openai_compat",
        "key_env": "GROK_API_KEY",
        "model_env": "GROK_MODEL",
        "base_env": "GROK_BASE_URL",
        "default_base": "https://api.x.ai/v1",
        "default_model": "grok-2-latest",
        "note": "ربط مباشر مع Grok من xAI",
    },
    {
        "id": "deepseek",
        "label": "DeepSeek",
        "kind": "openai_compat",
        "key_env": "DEEPSEEK_API_KEY",
        "model_env": "DEEPSEEK_MODEL",
        "base_env": "DEEPSEEK_BASE_URL",
        "default_base": "https://api.deepseek.com/v1",
        "default_model": "deepseek-chat",
        "note": "تكلفة منخفضة وأداء قوي في البرمجة والهندسة",
    },
    {
        "id": "groq",
        "label": "Groq (فائق السرعة)",
        "kind": "openai_compat",
        "key_env": "GROQ_API_KEY",
        "model_env": "GROQ_MODEL",
        "base_env": "GROQ_BASE_URL",
        "default_base": "https://api.groq.com/openai/v1",
        "default_model": "llama-3.3-70b-versatile",
        "note": "استجابة سريعة جدًا للمحادثات متعددة الوكلاء",
    },
    {
        "id": "freellm",
        "label": "FreeLLM / Gateway",
        "kind": "openai_compat",
        "key_env": "FREELLM_API_KEY",
        "model_env": "FREELLM_MODEL",
        "base_env": "FREELLM_BASE_URL",
        "default_base": "",
        "default_model": "",
        "note": "أي بوابة مجانية متوافقة مع OpenAI",
    },
    {
        "id": "openai_compat",
        "label": "OpenAI-Compatible مخصص",
        "kind": "openai_compat",
        "key_env": "COMPAT_API_KEY",
        "model_env": "COMPAT_MODEL",
        "base_env": "COMPAT_BASE_URL",
        "default_base": "",
        "default_model": "",
        "note": "لربط أي سيرفر محلي أو سحابي (LM Studio / vLLM / غيره)",
    },
    {
        "id": "ollama",
        "label": "Ollama (محلي بدون مفتاح)",
        "kind": "ollama",
        "key_env": "",
        "model_env": "OLLAMA_MODEL",
        "base_env": "OLLAMA_BASE_URL",
        "default_base": "http://127.0.0.1:11434",
        "default_model": "qwen2.5:7b",
        "note": "يعمل محليًا على جهازك بدون إنترنت أو مفتاح",
    },
    {
        "id": "stub",
        "label": "Stub (اختبار محلي تجريبي)",
        "kind": "stub",
        "key_env": "",
        "model_env": "",
        "base_env": "",
        "default_base": "",
        "default_model": "stub-local",
        "note": "لاختبار تسلسل الوكلاء والشات قبل إدخال مفاتيح حقيقية",
    },
]


def load_env(path=None):
    """قراءة .env بسيطة (KEY=value) من مجلد البرنامج. القيم لا تُطبع أبدًا."""
    path = path or ENV_PATH
    env = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    # Allow OS environment variables as fallback
    for k, v in os.environ.items():
        if k not in env and v:
            env[k] = v
    return env


def save_env(updates, path=None):
    """يحدّث مفاتيح معينة داخل .env المحلي مع الحفاظ على باقي السطور والتعليقات."""
    path = path or ENV_PATH
    lines = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    seen = set()
    new_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            k = stripped.split("=", 1)[0].strip()
            if k in updates:
                val = str(updates[k]).replace("\n", "").replace("\r", "")
                new_lines.append(f"{k}={val}")
                seen.add(k)
                continue
        new_lines.append(line)
    for k, v in updates.items():
        if k not in seen:
            val = str(v).replace("\n", "").replace("\r", "")
            new_lines.append(f"{k}={val}")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(new_lines) + "\n")
    return True


def mask_secret(val):
    if not val:
        return ""
    if len(val) <= 6:
        return "••••"
    return "••••" + val[-4:]


def load_assignments(path=None):
    """قراءة تخصيصات الوكلاء والوكلاء المخصصين وإعدادات النفق (Tunnel)."""
    path = path or ASSIGN_PATH
    default = {
        "default_provider": "",
        "tunnel_url": "",
        "agents": {},          # agent_id -> {provider, model, mode, webhook_url, role}
        "custom_agents": [],   # [{id, label, role, color, mode, provider, model, webhook_url}]
    }
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                default.update(data)
        except Exception:
            pass
    return default


def save_assignments(data, path=None):
    path = path or ASSIGN_PATH
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return data


def _http_post_json(url, payload, headers, timeout=90):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json", **headers}
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


class ProviderError(Exception):
    pass


class GeminiProvider:
    name = "gemini"
    label = "Google Gemini"
    is_stub = False

    def __init__(self, api_key, model="gemini-2.0-flash"):
        self.api_key = api_key
        self.model = model or "gemini-2.0-flash"

    def available(self):
        return bool(self.api_key)

    def chat(self, messages, system=None, model_override=None):
        mdl = model_override or self.model
        contents = []
        for m in messages:
            role = "model" if m.get("role") == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": m.get("content", "")}]})
        payload = {"contents": contents}
        if system:
            payload["systemInstruction"] = {"parts": [{"text": system}]}
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{mdl}:generateContent?key={self.api_key}"
        )
        try:
            out = _http_post_json(url, payload, {})
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "ignore")[:300]
            raise ProviderError(f"Gemini HTTP {e.code}: {body}")
        except Exception as e:
            raise ProviderError(f"Gemini: {e}")
        try:
            return out["candidates"][0]["content"]["parts"][0]["text"]
        except Exception:
            raise ProviderError(f"Gemini: رد غير متوقع: {str(out)[:300]}")


class AnthropicProvider:
    name = "anthropic"
    label = "Anthropic (Claude)"
    is_stub = False

    def __init__(self, api_key, model="claude-3-5-sonnet-20241022", base_url="https://api.anthropic.com"):
        self.api_key = api_key
        self.model = model or "claude-3-5-sonnet-20241022"
        self.base_url = (base_url or "https://api.anthropic.com").rstrip("/")

    def available(self):
        return bool(self.api_key)

    def chat(self, messages, system=None, model_override=None):
        mdl = model_override or self.model
        msgs = []
        for m in messages:
            role = "assistant" if m.get("role") == "assistant" else "user"
            msgs.append({"role": role, "content": m.get("content", "")})
        payload = {"model": mdl, "max_tokens": 1200, "messages": msgs}
        if system:
            payload["system"] = system
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
        }
        try:
            out = _http_post_json(self.base_url + "/v1/messages", payload, headers)
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "ignore")[:300]
            raise ProviderError(f"Claude HTTP {e.code}: {body}")
        except Exception as e:
            raise ProviderError(f"Claude: {e}")
        try:
            blocks = out.get("content") or []
            return "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
        except Exception:
            raise ProviderError(f"Claude: رد غير متوقع: {str(out)[:300]}")


class OpenAICompatProvider:
    """OpenRouter / OpenAI / Grok / DeepSeek / Groq / FreeLLM / أي بوابة OpenAI-compatible."""
    is_stub = False

    def __init__(self, name, label, base_url, api_key, model):
        self.name = name
        self.label = label
        self.base_url = (base_url or "").rstrip("/")
        self.api_key = api_key
        self.model = model

    def available(self):
        if self.name in ("openai", "openrouter", "grok", "deepseek", "groq"):
            return bool(self.base_url and self.api_key and self.model)
        return bool(self.base_url and self.model)

    def chat(self, messages, system=None, model_override=None):
        mdl = model_override or self.model
        msgs = []
        if system:
            msgs.append({"role": "system", "content": system})
        msgs += [{"role": m.get("role", "user"), "content": m.get("content", "")} for m in messages]
        headers = {}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        if self.name == "openrouter":
            headers["HTTP-Referer"] = "http://127.0.0.1:8765"
            headers["X-Title"] = "Maktab Fanny Agent Studio"
        url = self.base_url + "/chat/completions"
        try:
            out = _http_post_json(url, {"model": mdl, "messages": msgs}, headers)
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "ignore")[:300]
            raise ProviderError(f"{self.label}: HTTP {e.code} — {body}")
        except Exception as e:
            raise ProviderError(f"{self.label}: {e}")
        try:
            return out["choices"][0]["message"]["content"]
        except Exception:
            raise ProviderError(f"{self.label}: رد غير متوقع: {str(out)[:300]}")


class OllamaProvider:
    name = "ollama"
    label = "Ollama (محلي)"
    is_stub = False

    def __init__(self, base_url="http://127.0.0.1:11434", model="qwen2.5:7b"):
        self.base_url = (base_url or "http://127.0.0.1:11434").rstrip("/")
        self.model = model or "qwen2.5:7b"

    def available(self):
        try:
            with urllib.request.urlopen(self.base_url + "/api/tags", timeout=2) as r:
                return r.status == 200
        except Exception:
            return False

    def chat(self, messages, system=None, model_override=None):
        mdl = model_override or self.model
        msgs = []
        if system:
            msgs.append({"role": "system", "content": system})
        msgs += [{"role": m.get("role", "user"), "content": m.get("content", "")} for m in messages]
        try:
            out = _http_post_json(
                self.base_url + "/api/chat",
                {"model": mdl, "messages": msgs, "stream": False},
                {},
            )
        except Exception as e:
            raise ProviderError(f"Ollama: {e}")
        try:
            return out["message"]["content"]
        except Exception:
            raise ProviderError(f"Ollama: رد غير متوقع: {str(out)[:300]}")


class StubProvider:
    """مزود اختبار محلي — مُعلَّم بوضوح إنه تجريبي."""
    name = "stub"
    label = "مزود اختبار (Stub — تجريبي)"
    is_stub = True
    model = "stub-local"

    def available(self):
        return True

    def chat(self, messages, system=None, model_override=None):
        last = messages[-1].get("content", "") if messages else ""
        # Extract role hint from system prompt for a cleaner simulated handoff
        role_hint = ""
        if system:
            first_line = system.splitlines()[0]
            role_hint = first_line[:90]
        return (
            f"استلمت المهمة ({role_hint or 'وكيل'}). "
            f"راجعت الرسالة: «{last[:180]}» — "
            f"الرد ده تجريبي من Stub للتأكد من ترابط الشات. فعّل أي مفتاح API من تبويب «الربط والنماذج» للحصول على ردود ذكاء اصطناعي حقيقية."
        )


def build_providers(env=None):
    """يبني كل المزودات من .env."""
    env = env if env is not None else load_env()
    provs = {}
    for spec in PROVIDER_CATALOG:
        pid = spec["id"]
        if pid == "stub":
            provs[pid] = StubProvider()
        elif pid == "gemini":
            provs[pid] = GeminiProvider(
                env.get(spec["key_env"], ""),
                env.get(spec["model_env"], spec["default_model"]),
            )
        elif pid == "anthropic":
            provs[pid] = AnthropicProvider(
                env.get(spec["key_env"], ""),
                env.get(spec["model_env"], spec["default_model"]),
                env.get(spec["base_env"], spec["default_base"]),
            )
        elif pid == "ollama":
            provs[pid] = OllamaProvider(
                env.get(spec["base_env"], spec["default_base"]),
                env.get(spec["model_env"], spec["default_model"]),
            )
        else:
            provs[pid] = OpenAICompatProvider(
                pid,
                spec["label"],
                env.get(spec["base_env"], spec["default_base"]),
                env.get(spec["key_env"], ""),
                env.get(spec["model_env"], spec["default_model"]),
            )
    return provs


def get_connections_snapshot():
    """يرجّع حالة كل المزودات بدون كشف أي مفتاح سري كامل."""
    env = load_env()
    provs = build_providers(env)
    out = []
    for spec in PROVIDER_CATALOG:
        pid = spec["id"]
        p = provs.get(pid)
        key_val = env.get(spec["key_env"], "") if spec["key_env"] else ""
        model_val = env.get(spec["model_env"], spec["default_model"]) if spec["model_env"] else spec["default_model"]
        base_val = env.get(spec["base_env"], spec["default_base"]) if spec["base_env"] else spec["default_base"]
        out.append({
            "id": pid,
            "label": spec["label"],
            "kind": spec["kind"],
            "note": spec["note"],
            "key_env": spec["key_env"],
            "model_env": spec["model_env"],
            "base_env": spec["base_env"],
            "has_key": bool(key_val),
            "key_masked": mask_secret(key_val),
            "model": model_val,
            "base_url": base_val,
            "available": bool(p and p.available()),
            "is_stub": bool(p and getattr(p, "is_stub", False)),
        })
    return out


def test_provider(provider_id, model_override=None):
    """يختبر اتصال مزود واحد فعليًا ويرجّع الزمن والنتيجة."""
    provs = build_providers()
    p = provs.get(provider_id)
    if not p:
        return {"ok": False, "error": f"مزود غير معروف: {provider_id}"}
    if not p.available():
        return {"ok": False, "error": f"المزود {p.label} غير مضبوط بعد (راجع المفتاح أو العنوان)."}
    t0 = time.time()
    try:
        reply = p.chat([{"role": "user", "content": "قل: متصل بنجاح فقط"}],
                       system="أجب بجملة قصيرة جدًا بالعربية.",
                       model_override=model_override)
        ms = int((time.time() - t0) * 1000)
        return {"ok": True, "latency_ms": ms, "reply": reply[:200], "is_stub": bool(getattr(p, "is_stub", False))}
    except Exception as e:
        ms = int((time.time() - t0) * 1000)
        return {"ok": False, "latency_ms": ms, "error": str(e)}
