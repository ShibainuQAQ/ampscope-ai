from hashlib import sha256
from threading import RLock

from app.core.config import settings

SERVICE = "AmpScope AI"
ACCOUNT = "Kimi API key"
OFFICIAL_URL = "https://api.moonshot.cn/v1"
desktop_enabled = False
_verified: bytes | None = None
_lock = RLock()


def _vault():
    from keyring.backends.Windows import WinVaultKeyring

    return WinVaultKeyring()


def credential() -> tuple[str, str, str]:
    """Return the active key, its source, and its intended destination."""
    with _lock:
        saved = _vault().get_password(SERVICE, ACCOUNT) if desktop_enabled else None
        if saved:
            return saved, "windows", OFFICIAL_URL
        fallback = settings.moonshot_api_key.strip()
        return fallback, "environment" if fallback else "none", settings.kimi_base_url


def status() -> dict[str, str | bool]:
    with _lock:
        key, source, url = credential()
        fingerprint = sha256(f"{url}\0{key}".encode()).digest()
        return {"source": source, "verified": bool(key and fingerprint == _verified)}


def save(key: str) -> None:
    global _verified
    key = key.strip()
    if not key or len(key) > 512 or any(c.isspace() for c in key):
        raise ValueError("请输入完整的 API Key。")
    with _lock:
        _vault().set_password(SERVICE, ACCOUNT, key)
        _verified = None


def clear() -> None:
    global _verified
    with _lock:
        vault = _vault()
        if vault.get_password(SERVICE, ACCOUNT) is not None:
            vault.delete_password(SERVICE, ACCOUNT)
        _verified = None


def mark_verified(key: str, url: str) -> None:
    global _verified
    with _lock:
        _verified = sha256(f"{url}\0{key}".encode()).digest()
