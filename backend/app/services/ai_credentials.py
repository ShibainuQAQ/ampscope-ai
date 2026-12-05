import json
import re
from dataclasses import dataclass, field
from hashlib import sha256
from threading import RLock

from app.core.config import settings
from app.services.ai_providers import DEFAULT_PROFILE, PROFILES, ProviderProfile

SERVICE = "AmpScope AI"
PREFERENCES = "AI preferences"
MODEL_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,95}\Z")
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


class ConfigurationError(ValueError):
    """A validation error whose message can be shown in the app."""


def _vault():
    from keyring.backends.Windows import WinVaultKeyring

    return WinVaultKeyring()


def _account(profile_id: str) -> str:
    return "Kimi API key" if profile_id == DEFAULT_PROFILE else f"AI API key: {profile_id}"


def _preferences() -> tuple[str, dict[str, str]]:
    raw = _vault().get_password(SERVICE, PREFERENCES) if desktop_enabled else None
    if not raw:
        return DEFAULT_PROFILE, {}
    saved = json.loads(raw)
    return saved["active"], saved["models"]


def _profile(profile_id: str) -> ProviderProfile:
    if not isinstance(profile_id, str) or profile_id not in PROFILES:
        raise ConfigurationError("请选择支持的 API 通道。")
    return PROFILES[profile_id]


def _connection(profile: ProviderProfile, model: str) -> Connection:
    saved = _vault().get_password(SERVICE, _account(profile.id)) if desktop_enabled else None
    if saved:
        return Connection(profile, model, saved, "windows", profile.base_url)
    if profile.id == DEFAULT_PROFILE and (fallback := settings.moonshot_api_key.strip()):
        return Connection(profile, model, fallback, "environment", settings.kimi_base_url)
    return Connection(profile, model, "", "none", profile.base_url)


def _model(profile: ProviderProfile, models: dict[str, str]) -> str:
    default = settings.kimi_model if profile.id == DEFAULT_PROFILE else profile.models[0]
    return models.get(profile.id, default)


def credential(profile_id: str | None = None, model: str | None = None) -> Connection:
    with _lock:
        active, models = _preferences()
        profile = _profile(active if profile_id is None else profile_id)
        return _connection(
            profile, _model(profile, models) if model is None else _validated_model(model)
        )


def _validated_model(model: str) -> str:
    if not isinstance(model, str) or not MODEL_ID.fullmatch(model.strip()):
        raise ConfigurationError("请输入正确的模型 ID。")
    return model.strip()


def _fingerprint(conn: Connection) -> bytes:
    return sha256(f"{conn.base_url}\0{conn.model}\0{conn.key}".encode()).digest()


def status(profile_id: str | None = None) -> dict[str, str | bool]:
    with _lock:
        conn = credential(profile_id)
        active, _ = _preferences()
        return {
            "profile": conn.profile.id,
            "active_profile": active,
            "model": conn.model,
            "source": conn.source,
            "endpoint_override": conn.base_url != conn.profile.base_url,
            "verified": bool(conn.key and _fingerprint(conn) == _verified.get(conn.profile.id)),
        }


def configure(profile_id: str, model: str, key: str = "") -> None:
    profile = _profile(profile_id)
    model = _validated_model(model)
    if not isinstance(key, str):
        raise ConfigurationError("请输入完整的 API Key。")
    key = key.strip()
    if key and (not 16 <= len(key) <= 512 or any(c.isspace() for c in key)):
        raise ConfigurationError("请输入完整的 API Key。")
    with _lock:
        vault = _vault()
        _, models = _preferences()
        if key:
            vault.set_password(SERVICE, _account(profile.id), key)
            _verified.pop(profile.id, None)
        models[profile.id] = model
        vault.set_password(
            SERVICE, PREFERENCES, json.dumps({"active": profile.id, "models": models})
        )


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
