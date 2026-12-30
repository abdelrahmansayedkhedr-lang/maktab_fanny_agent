"""[TEST-MOCK] HTTP protocol tests with local ephemeral credentials only."""

import secrets
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.mock_providers_server_TEST import create_mock_provider_server
from core.providers import GeminiProvider, OpenAICompatProvider, ProviderError
from ai.models import choose


def verify():
    secret = secrets.token_hex(24)
    servers = [create_mock_provider_server(valid_key=secret) for _ in range(2)]
    for server in servers:
        threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        urls = [f"http://127.0.0.1:{s.server_port}" for s in servers]
        send = lambda p: p.chat([dict(role="user", content="TEST")])
        gem = lambda key: GeminiProvider(key, "TEST", base_url=urls[0])
        compat = lambda key: OpenAICompatProvider(
            "openai", "TEST", urls[1] + "/v1", key, "TEST"
        )
        assert send(gem(secret)) == "TEST-OK-GEMINI"
        assert send(compat(secret)) == "TEST-OK-OPENAI"
        for factory in (gem, compat):
            try:
                send(factory("wrong"))
            except ProviderError as e:
                assert e.error_code == "AUTH_401" and secret not in str(e)
            else:
                raise AssertionError("expected 401")
        env = {"GEMINI_API_KEY": secret, "OPENAI_API_KEY": secret}
        assert choose("", env).name == "gemini"
        assert choose("openai", env).name == "openai"
        for pid in ("stub", ""):
            try:
                choose(pid, {})
            except RuntimeError as e:
                assert "لا يوجد أي مزود" in str(e)
            else:
                raise AssertionError("expected rejection")
        print("[TEST-MOCK] 8/8 HTTP + provider policy")
    finally:
        for s in servers:
            s.shutdown()
            s.server_close()


if __name__ == "__main__":
    verify()
