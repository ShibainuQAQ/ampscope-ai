import sys
import json
import re
from dataclasses import dataclass, field
from hashlib import sha256
from threading import RLock
from urllib.parse import urlsplit

from app.core.config import settings
from app.services.ai_providers import DEFAULT_PROFILE, PROFILES, ProviderProfile

SERVICE = "AmpScope AI"
PREFERENCES = "AI preferences"
MODEL_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/#-]{0,95}\Z")
LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}
PROTOCOL_ALIASES = {
    "google-generative-ai": "google-generative-ai",
    "openai": "openai",
    "openai-completions": "openai",
    "openai-responses": "openai-responses",
    "anthropic": "anthropic",
    "anthropic-messages": "anthropic",
}
desktop_enabled = False
_verified: dict[str, bytes] = {}
_lock = RLock()


@dataclass(frozen=True)
class Connection:
    profile: ProviderProfile
    model: str
    key: str = field(repr=False)
    source: str
    base_url: str = field(repr=False)
    protocol: str | None = None

    @property
    def effective_protocol(self) -> str:
        return self.protocol or self.profile.protocol


class ConfigurationError(ValueError):
    """A validation error whose message can be shown in the app."""


class _SessionVault:
    def __init__(self):
        self.entries = {}

    def get_password(self, service, account):
        return self.entries.get((service, account))

    def set_password(self, service, account, value):
        self.entries[service, account] = value

    def delete_password(self, service, account):
        self.entries.pop((service, account), None)


_linux_vault = None


def _vault():
    global _linux_vault
    if sys.platform.startswith("linux"):
        if _linux_vault is None:
            try:
                from keyring.backends.SecretService import Keyring

                candidate = Keyring()
                candidate.get_password(SERVICE, PREFERENCES)
                _linux_vault = candidate
            except Exception:
                # No unlocked desktop keyring. Never fall back to a file.
                _linux_vault = _SessionVault()
        return _linux_vault
    if sys.platform == "darwin":
        from keyring.backends.macOS import Keyring

        return Keyring()

    from keyring.backends.Windows import WinVaultKeyring

    return WinVaultKeyring()


def _account(profile_id: str) -> str:
    return "Kimi API key" if profile_id == DEFAULT_PROFILE else f"AI API key: {profile_id}"


def _is_local_url(url: str) -> bool:
    host = (urlsplit(url).hostname or "").lower()
    return host in LOCAL_HOSTS


def _preferences() -> tuple[str, dict[str, str], dict[str, str], dict[str, str]]:
    if not desktop_enabled:
        active = settings.ai_profile.strip() or DEFAULT_PROFILE
        models = {active: settings.ai_model.strip()} if settings.ai_model.strip() else {}
        base_urls = {active: settings.ai_base_url.strip()} if settings.ai_base_url.strip() else {}
        protocols = {active: settings.ai_protocol.strip()} if settings.ai_protocol.strip() else {}
        return active, models, base_urls, protocols

    raw = _vault().get_password(SERVICE, PREFERENCES)
    if not raw:
        return DEFAULT_PROFILE, {}, {}, {}
    saved = json.loads(raw)
    return (
        saved.get("active", DEFAULT_PROFILE),
        dict(saved.get("models", {})),
        dict(saved.get("base_urls", {})),
        dict(saved.get("protocols", {})),
    )


def _profile(profile_id: str) -> ProviderProfile:
    if not isinstance(profile_id, str) or profile_id not in PROFILES:
        raise ConfigurationError("请选择支持的 API 通道。")
    return PROFILES[profile_id]


def _connection(
    profile: ProviderProfile,
    model: str,
    base_urls: dict[str, str],
    protocols: dict[str, str],
) -> Connection:
    saved = _vault().get_password(SERVICE, _account(profile.id)) if desktop_enabled else None
    override_url = base_urls.get(profile.id, "")
    resolved_protocol = protocols.get(profile.id) or profile.protocol
    if saved:
        return Connection(
            profile,
            model,
            saved,
            ("session" if isinstance(_linux_vault, _SessionVault) else
             {"darwin": "keychain", "win32": "windows"}.get(sys.platform, "secret-service")),
            override_url or profile.base_url,
            resolved_protocol,
        )
    server_profile = settings.ai_profile.strip() or DEFAULT_PROFILE
    if not desktop_enabled and profile.id == server_profile:
        environment_key = settings.ai_api_key.strip()
        if profile.id == DEFAULT_PROFILE and not environment_key:
            environment_key = settings.moonshot_api_key.strip()
        default_url = settings.kimi_base_url if profile.id == DEFAULT_PROFILE else profile.base_url
        if environment_key:
            return Connection(
                profile,
                model,
                environment_key,
                "environment",
                override_url or default_url,
                resolved_protocol,
            )
    if desktop_enabled and profile.id == DEFAULT_PROFILE and (
        fallback := settings.moonshot_api_key.strip()
    ):
        return Connection(
            profile,
            model,
            fallback,
            "environment",
            override_url or settings.kimi_base_url,
            resolved_protocol,
        )
    resolved_url = override_url or profile.base_url
    if _is_local_url(resolved_url):
        return Connection(profile, model, "", "local", resolved_url, resolved_protocol)
    return Connection(profile, model, "", "none", resolved_url, resolved_protocol)


def _model(profile: ProviderProfile, models: dict[str, str]) -> str:
    default = settings.kimi_model if profile.id == DEFAULT_PROFILE else profile.models[0]
    return models.get(profile.id, default)


def credential(profile_id: str | None = None, model: str | None = None) -> Connection:
    with _lock:
        active, models, base_urls, protocols = _preferences()
        profile = _profile(active if profile_id is None else profile_id)
        return _connection(
            profile,
            _model(profile, models) if model is None else _validated_model(model),
            base_urls,
            protocols,
        )


def _validated_model(model: str) -> str:
    if not isinstance(model, str) or not MODEL_ID.fullmatch(model.strip()):
        raise ConfigurationError("请输入正确的模型 ID。")
    return model.strip()


def _validated_base_url(base_url: str) -> str:
    if not isinstance(base_url, str):
        raise ConfigurationError("请输入正确的请求地址（Base URL）。")
    cleaned = base_url.strip()
    if not cleaned:
        return ""
    parsed = urlsplit(cleaned)
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in {"https", "http"} or not host:
        raise ConfigurationError("请求地址必须以 https:// 或本地 http:// 开头。")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ConfigurationError("请求地址不能包含凭据、查询参数或锚点。")
    if parsed.scheme == "http" and not _is_local_url(cleaned):
        raise ConfigurationError(
            "仅本机地址（127.0.0.1 / localhost）允许 HTTP，远程接口请使用 HTTPS。"
        )
    return cleaned.rstrip("/")


def _validated_protocol(protocol: str) -> str:
    if not isinstance(protocol, str) or protocol.strip().lower() not in PROTOCOL_ALIASES:
        raise ConfigurationError("请选择受支持的 API 请求协议。")
    return PROTOCOL_ALIASES[protocol.strip().lower()]


def _fingerprint(conn: Connection) -> bytes:
    return sha256(
        f"{conn.effective_protocol}\0{conn.base_url.rstrip('/')}\0{conn.model}\0{conn.key}".encode()
    ).digest()


def status(profile_id: str | None = None) -> dict[str, str | bool]:
    with _lock:
        conn = credential(profile_id)
        active, _, _, _ = _preferences()
        effective_url = conn.base_url.rstrip("/")
        default_url = conn.profile.base_url.rstrip("/")
        return {
            "profile": conn.profile.id,
            "active_profile": active,
            "model": conn.model,
            "source": conn.source,
            "base_url": conn.base_url,
            "default_base_url": conn.profile.base_url,
            "protocol": conn.effective_protocol,
            "key_optional": _is_local_url(conn.base_url),
            "endpoint_override": effective_url != default_url,
            "verified": bool(
                (conn.key or conn.source == "local")
                and _fingerprint(conn) == _verified.get(conn.profile.id)
            ),
        }


def configure(
    profile_id: str,
    model: str,
    key: str = "",
    base_url: str | None = None,
    protocol: str | None = None,
) -> None:
    profile = _profile(profile_id)
    model = _validated_model(model)
    if not isinstance(key, str):
        raise ConfigurationError("请输入完整的 API Key。")
    key = key.strip()
    if key and (not 4 <= len(key) <= 512 or any(c.isspace() for c in key)):
        raise ConfigurationError("请输入完整的 API Key（4–512 个非空白字符）。")
    cleaned_url = _validated_base_url(base_url) if base_url is not None else None
    cleaned_protocol = _validated_protocol(protocol) if protocol else None
    with _lock:
        vault = _vault()
        _, models, base_urls, protocols = _preferences()
        if key:
            vault.set_password(SERVICE, _account(profile.id), key)
            _verified.pop(profile.id, None)
        models[profile.id] = model
        if cleaned_url is not None:
            if not cleaned_url or cleaned_url == profile.base_url.rstrip("/"):
                base_urls.pop(profile.id, None)
            else:
                base_urls[profile.id] = cleaned_url
            _verified.pop(profile.id, None)
        if cleaned_protocol is not None:
            if cleaned_protocol == profile.protocol:
                protocols.pop(profile.id, None)
            else:
                protocols[profile.id] = cleaned_protocol
            _verified.pop(profile.id, None)
        payload = {"active": profile.id, "models": models}
        if base_urls:
            payload["base_urls"] = base_urls
        if protocols:
            payload["protocols"] = protocols
        vault.set_password(SERVICE, PREFERENCES, json.dumps(payload))


def clear(profile_id: str) -> None:
    profile = _profile(profile_id)
    with _lock:
        vault = _vault()
        account = _account(profile.id)
        if vault.get_password(SERVICE, account) is not None:
            vault.delete_password(SERVICE, account)
        _verified.pop(profile.id, None)


def mark_verified(conn: Connection) -> None:
    with _lock:
        _verified[conn.profile.id] = _fingerprint(conn)
