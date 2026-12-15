import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.services import ai_credentials, llm_client
from app.services.ai_credentials import Connection
from app.services.ai_providers import DEFAULT_PROFILE, PROFILES


@pytest.fixture
def vault(monkeypatch):
    class Vault:
        values = {}

        def get_password(self, service, account):
            return self.values.get((service, account))

        def set_password(self, service, account, value):
            self.values[service, account] = value

        def delete_password(self, service, account):
            del self.values[service, account]

    storage = Vault()
    monkeypatch.setattr(ai_credentials, "_vault", lambda: storage)
    monkeypatch.setattr(ai_credentials, "desktop_enabled", True)
    monkeypatch.setattr(ai_credentials, "_verified", {})
    monkeypatch.setattr(settings, "moonshot_api_key", "dummy-environment-key")
    monkeypatch.setattr(settings, "kimi_base_url", "https://example.invalid/v1")
    return storage


def test_preserve_legacy_key_and_isolate_coding_subscription(vault):
    vault.set_password(ai_credentials.SERVICE, "Kimi API key", "dummy-old-kimi-open-key")
    assert ai_credentials.credential().key == "dummy-old-kimi-open-key"
    assert ai_credentials.credential("kimi-code-cn").source == "none"
    ai_credentials.configure("kimi-code-cn", "kimi-for-coding", "dummy-coding-only-key")
    conn = ai_credentials.credential()
    assert (conn.profile.id, conn.model, conn.key) == (
        "kimi-code-cn",
        "kimi-for-coding",
        "dummy-coding-only-key",
    )
    assert conn.base_url == "https://api.kimi.com/coding/v1"
    assert ai_credentials.credential(DEFAULT_PROFILE).key == "dummy-old-kimi-open-key"
    ai_credentials.mark_verified(conn)
    assert ai_credentials.status()["verified"] is True
    ai_credentials.configure("kimi-code-cn", "k3-256k")
    assert ai_credentials.status()["verified"] is False
    ai_credentials.clear("kimi-code-cn")
    assert ai_credentials.credential().source == "none"
    ai_credentials.clear(DEFAULT_PROFILE)
    assert ai_credentials.credential(DEFAULT_PROFILE).source == "environment"


def test_catalog_status_and_same_host_different_minimax_plans(vault):
    ai_credentials.configure("minimax-global", "MiniMax-M3", "dummy-minimax-paid-key")
    ai_credentials.configure("minimax-global-plan", "MiniMax-M2.7", "dummy-minimax-plan-key")
    assert ai_credentials.credential("minimax-global").key == "dummy-minimax-paid-key"
    assert ai_credentials.credential().key == "dummy-minimax-plan-key"
    with TestClient(app) as client:
        catalog = client.get("/api/ai/catalog")
        status = client.get("/api/ai/status", params={"profile": "minimax-global"})
        invalid = client.get("/api/ai/status", params={"profile": "https://example.invalid"})
    assert len({profile["vendor"] for profile in catalog.json()}) == 10
    assert status.json()["active_profile"] == "minimax-global-plan"
    assert status.json()["model"] == "MiniMax-M3"
    assert "dummy-" not in status.text
    assert invalid.status_code == 400


@pytest.mark.parametrize("code, expected", [(401, "鉴权"), (402, "额度"), (429, "受限")])
def test_diagnosis_errors_never_return_upstream_secrets(monkeypatch, code, expected):
    from app.api.routes import diagnosis

    def reject(_request):
        raise llm_client.ProviderError(code, "sentinel-dummy-key")

    monkeypatch.setattr(diagnosis, "diagnose_amplifier", reject)
    with TestClient(app) as client:
        result = client.post(
            "/api/diagnosis",
            json={
                "metrics": {
                    "freq_fundamental": 1000,
                    "vpp": 2,
                    "vrms": 0.7,
                    "thd_percent": 1,
                    "harmonics": [],
                    "sample_count": 2048,
                }
            },
        )
    assert result.status_code == 502
    assert expected in result.json()["detail"]
    assert "sentinel-dummy-key" not in result.text


@pytest.mark.parametrize(
    "profile_id, path",
    [
        ("claude", "/v1/messages"),
        ("openai", "/v1/chat/completions"),
        ("kimi-code-cn", "/coding/v1/chat/completions"),
        ("kimi-cn", "/v1/chat/completions"),
        ("deepseek", "/chat/completions"),
        ("gemini", "/v1beta/openai/chat/completions"),
        ("glm-cn", "/api/paas/v4/chat/completions"),
        ("mimo-plan-sgp", "/v1/chat/completions"),
        ("minimax-global-plan", "/v1/chat/completions"),
    ],
)
def test_verification_uses_correct_protocol_without_waveform(monkeypatch, profile_id, path):
    profile = PROFILES[profile_id]
    conn = Connection(
        profile, profile.models[0], "dummy-connection-check", "windows", profile.base_url
    )
    monkeypatch.setattr(ai_credentials, "credential", lambda _profile=None: conn)
    monkeypatch.setattr(ai_credentials, "_verified", {})
    requests = []

    def handle(request: httpx.Request):
        requests.append(request)
        assert request.url.path == path
        assert json.loads(request.content)["messages"] == [
            {"role": "user", "content": "Reply with OK."}
        ]
        if profile.protocol == "anthropic":
            assert request.headers["x-api-key"] == conn.key
            assert "Authorization" not in request.headers
            return httpx.Response(200, json={"content": [{"type": "text", "text": "OK"}]})
        assert request.headers["Authorization"] == f"Bearer {conn.key}"
        return httpx.Response(200, json={"choices": [{"message": {"content": "OK"}}]})

    transport = httpx.MockTransport(handle)
    local = httpx.Client(transport=transport)
    monkeypatch.setattr(llm_client.httpx, "Client", lambda **_: local)
    llm_client.verify_connection(profile_id)
    assert len(requests) == 1
    assert profile_id in ai_credentials._verified
    assert "超时" in llm_client.public_ai_error(httpx.ReadTimeout("upstream info"))


def test_custom_endpoint_protocol_and_opencode_local(vault, monkeypatch):
    # Custom remote URL must use HTTPS; local loopback allows HTTP without an API key
    with pytest.raises(ai_credentials.ConfigurationError):
        ai_credentials.configure(
            "custom", "gpt-5.2", "", "http://remote.example.com/v1", "openai"
        )

    ai_credentials.configure(
        "opencode-free", "deepseek-v4.1-flash-free", "", "http://127.0.0.1:8787/v1", "openai"
    )
    local_status = ai_credentials.status("opencode-free")
    assert local_status["source"] == "local"
    assert local_status["key_optional"] is True
    assert local_status["base_url"] == "http://127.0.0.1:8787/v1"
    assert local_status["endpoint_override"] is False

    # Override endpoint & protocol on custom profile, verify Responses API routing, then reset URL
    ai_credentials.configure(
        "custom",
        "gpt-6-astra",
        "dummy-custom-key",
        "https://opencode.ai/inference/openai/v1/",
        "openai-responses",
    )
    conn = ai_credentials.credential("custom")
    assert conn.base_url == "https://opencode.ai/inference/openai/v1"
    assert conn.effective_protocol == "openai-responses"
    assert ai_credentials.status("custom")["endpoint_override"] is True

    requests = []

    def handle(request: httpx.Request):
        requests.append(request)
        assert request.url.path == "/inference/openai/v1/responses"
        body = json.loads(request.content)
        assert body["model"] == "gpt-6-astra"
        assert body["input"] == "Reply with OK."
        assert body["max_output_tokens"] == 256
        assert request.headers["Authorization"] == "Bearer dummy-custom-key"
        return httpx.Response(200, json={"output_text": "OK"})

    local_client = httpx.Client(transport=httpx.MockTransport(handle))
    monkeypatch.setattr(llm_client.httpx, "Client", lambda **_: local_client)
    llm_client.verify_connection("custom")
    assert len(requests) == 1
    assert ai_credentials.status("custom")["verified"] is True

    ai_credentials.configure("custom", "gpt-6-astra", "", "", "openai")
    reset_status = ai_credentials.status("custom")
    assert reset_status["endpoint_override"] is False
    assert reset_status["protocol"] == "openai"
    assert reset_status["verified"] is False


def test_custom_endpoint_and_opencode_cloud_protocols(vault, monkeypatch):
    # Remote custom endpoints require HTTPS
    with pytest.raises(ai_credentials.ConfigurationError):
        ai_credentials.configure(
            "custom", "gpt-5", "", "http://remote.example.com/v1", "openai"
        )

    orig_client = httpx.Client
    recorded: list[httpx.Request] = []

    def handle(request: httpx.Request):
        recorded.append(request)
        if request.url.path == "/zen/v1/messages":
            assert request.headers["x-api-key"] == "dummy-opencode-key"
            return httpx.Response(200, json={"content": [{"type": "text", "text": "OK"}]})
        if request.url.path == "/zen/v1/models/gemini-3.5-flash:generateContent":
            assert request.headers["x-goog-api-key"] == "dummy-opencode-key"
            body = json.loads(request.content)
            assert body["contents"][0]["parts"][0]["text"] == "Reply with OK."
            assert body["generationConfig"]["maxOutputTokens"] == 256
            return httpx.Response(
                200,
                json={
                    "candidates": [
                        {
                            "content": {
                                "parts": [
                                    {"text": "thinking...", "thought": True},
                                    {"text": "OK"},
                                ]
                            }
                        }
                    ]
                },
            )
        if request.url.path == "/zen/v1/responses":
            body = json.loads(request.content)
            assert body["model"] == "gpt-5"
            assert body["input"] == "Reply with OK."
            assert body["max_output_tokens"] == 256
            assert request.headers["Authorization"] == "Bearer dummy-custom-key"
            return httpx.Response(200, json={"output_text": "OK"})
        raise AssertionError(f"Unexpected path: {request.url}")

    transport = httpx.MockTransport(handle)
    monkeypatch.setattr(
        llm_client.httpx, "Client", lambda **kwargs: orig_client(transport=transport)
    )

    # 1. OpenCode Zen Anthropic (baseURL https://opencode.ai/zen -> /zen/v1/messages)
    ai_credentials.configure(
        "opencode-anthropic",
        "claude-sonnet-4-6",
        "dummy-opencode-key",
        "https://opencode.ai/zen",
        "anthropic-messages",
    )
    llm_client.verify_connection("opencode-anthropic")

    # 2. OpenCode Zen Google (google-generative-ai -> /zen/v1/models/{model}:generateContent)
    ai_credentials.configure(
        "opencode-google",
        "gemini-3.5-flash",
        "dummy-opencode-key",
        "https://opencode.ai/zen/v1",
        "google-generative-ai",
    )
    llm_client.verify_connection("opencode-google")

    # 3. Custom endpoint + openai-responses override, then restore default
    ai_credentials.configure(
        "custom",
        "gpt-5",
        "dummy-custom-key",
        "https://opencode.ai/zen/v1/",
        "openai-responses",
    )
    conn = ai_credentials.credential("custom")
    assert conn.base_url == "https://opencode.ai/zen/v1"
    assert conn.effective_protocol == "openai-responses"
    assert ai_credentials.status("custom")["endpoint_override"] is True

    llm_client.verify_connection("custom")
    assert [r.url.path for r in recorded] == [
        "/zen/v1/messages",
        "/zen/v1/models/gemini-3.5-flash:generateContent",
        "/zen/v1/responses",
    ]
    assert ai_credentials.status("custom")["verified"] is True

    ai_credentials.configure("custom", "gpt-5", "", "", "openai")
    reset_status = ai_credentials.status("custom")
    assert reset_status["endpoint_override"] is False
    assert reset_status["protocol"] == "openai"
    assert reset_status["verified"] is False


def test_legacy_and_zen_are_independent(vault):
    ai_credentials.configure("opencode-claude", "claude-sonnet-5-5", "old-key")
    ai_credentials.configure("opencode-anthropic", "claude-sonnet-4-6", "zen-key")
    legacy = ai_credentials.credential("opencode-claude")
    assert legacy.key == "old-key"
    assert llm_client._anthropic_endpoint(legacy.base_url).endswith("/inference/anthropic/messages")
    assert ai_credentials.credential().key == "zen-key"


def test_remote_override_never_inherits_local_mode(vault):
    ai_credentials.configure("opencode-free", "model", "", "https://example.com/v1")
    assert ai_credentials.status("opencode-free")["source"] == "none"
    ai_credentials.configure("custom", "model", "", "http://localhost:11434/v1")
    assert ai_credentials.credential().source == "local"
