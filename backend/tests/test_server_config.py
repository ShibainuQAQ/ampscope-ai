from app.core.config import settings
from app.services import ai_credentials
from app.services.ai_providers import DEFAULT_PROFILE


def configure_server(monkeypatch, **values):
    monkeypatch.setattr(ai_credentials, "desktop_enabled", False)
    defaults = {
        "ai_profile": "",
        "ai_api_key": "",
        "ai_base_url": "",
        "ai_model": "",
        "ai_protocol": "",
        "moonshot_api_key": "",
        "kimi_base_url": "https://api.moonshot.cn/v1",
        "kimi_model": "kimi-k2.6",
    }
    for name, value in (defaults | values).items():
        monkeypatch.setattr(settings, name, value)


def test_server_environment_supports_non_kimi_profile(monkeypatch):
    configure_server(
        monkeypatch,
        ai_profile="deepseek",
        ai_api_key="dummy-server-key",
        ai_model="deepseek-v4-pro",
        moonshot_api_key="dummy-unrelated-kimi-key",
    )

    conn = ai_credentials.credential()
    assert conn.profile.id == "deepseek"
    assert conn.model == "deepseek-v4-pro"
    assert conn.key == "dummy-server-key"
    assert conn.source == "environment"
    assert conn.base_url == "https://api.deepseek.com"
    assert ai_credentials.status()["active_profile"] == "deepseek"

    # The active server's credentials must not leak into another provider's status.
    other = ai_credentials.credential(DEFAULT_PROFILE)
    assert other.source == "none"
    assert other.key == ""


def test_server_environment_keeps_legacy_kimi_fallback(monkeypatch):
    configure_server(
        monkeypatch,
        moonshot_api_key="dummy-legacy-key",
        kimi_base_url="https://example.invalid/v1",
        kimi_model="kimi-k2.5",
    )

    conn = ai_credentials.credential()
    assert conn.profile.id == DEFAULT_PROFILE
    assert conn.model == "kimi-k2.5"
    assert conn.key == "dummy-legacy-key"
    assert conn.source == "environment"
    assert conn.base_url == "https://example.invalid/v1"


def test_server_environment_supports_keyless_local_provider(monkeypatch):
    configure_server(monkeypatch, ai_profile="opencode-free")

    conn = ai_credentials.credential()
    assert conn.profile.id == "opencode-free"
    assert conn.source == "local"
    assert conn.key == ""
    assert conn.base_url == "http://127.0.0.1:8787/v1"
