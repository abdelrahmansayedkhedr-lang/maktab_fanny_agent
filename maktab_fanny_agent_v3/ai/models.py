"""Policy for local or explicitly approved remote inference."""

import json
from monitoring.limits import reserve
from ai.guard import clean
from core.providers import build_providers, load_env, NO_PROVIDER_ERROR
from monitoring.store import BASE


def choose(requested, env):
    models = build_providers(env)
    if requested:
        if requested in models and models[requested].available():
            return models[requested]
        raise RuntimeError(NO_PROVIDER_ERROR)
    if models["ollama"].available():
        return models["ollama"]
    for name, model in models.items():
        if name == "ollama":
            continue
        if name in (
            "free_llm",
            "freellm",
            "openai_compatible",
            "openai_compat",
        ) and not getattr(model, "api_key", ""):
            continue
        if model.available():
            return model
    raise RuntimeError(NO_PROVIDER_ERROR)


def estimate(text):
    return (len(text.encode("utf8")) + 2) // 3


def complete(provider, messages, system, model=None):
    env = load_env()
    pid = provider.name.upper()
    cap = int(env.get(pid + "_INPUT_TOKENS", 4096))
    messages = [dict(role=m["role"], content=clean(m["content"])) for m in messages]
    system = clean(system)
    if estimate(system + json.dumps(messages, ensure_ascii=False)) > cap:
        if len(messages) > 1:
            summary = [l[:100] for l in messages[0]["content"].splitlines()[-4:]]
            messages[0]["content"] = "ملخص مقتطف من آخر أربع رسائل: " + " ".join(
                summary
            )
        if estimate(system + json.dumps(messages, ensure_ascii=False)) > cap:
            raise ValueError("تجاوزت حد السياق. اختصر السؤال أو قلل المصادر.")
    reserve(pid, estimate(system + json.dumps(messages, ensure_ascii=False)), env)
    return clean(provider.chat(messages, system=system, model_override=model))


def rerank(question, hits, version):
    env = load_env()
    pid = env.get("ERTH_RERANK_PROVIDER")
    if not pid:
        raise ValueError("إعادة الترتيب معطلة. اضبط ERTH_RERANK_PROVIDER في .env")
    provider = choose(pid, env)
    payload = {
        "question": question,
        "evidence": [{"id": h["id"], "text": h["text"]} for h in hits],
    }
    prompt = (BASE / "prompts" / (version + ".txt")).read_text(encoding="utf8")
    result = json.loads(
        complete(
            provider,
            [{"role": "user", "content": json.dumps(payload, ensure_ascii=False)}],
            prompt,
        )
    )
    by_id = {h["id"]: h for h in hits}
    ids = result["ids"]
    if (
        not isinstance(ids, list)
        or any(type(i) != int or i not in by_id for i in ids)
        or len(set(ids)) != len(ids)
    ):
        raise ValueError("معرفات غير موثقة")
    return [by_id[i] for i in ids]
