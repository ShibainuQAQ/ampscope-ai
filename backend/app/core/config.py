import os
import sys
from pathlib import Path

from pydantic import NonNegativeInt, PositiveInt
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env files."""

    moonshot_api_key: str = ""
    kimi_base_url: str = "https://api.moonshot.cn/v1"
    kimi_model: str = "kimi-k2.6"
    ai_profile: str = ""
    ai_api_key: str = ""
    ai_base_url: str = ""
    ai_model: str = ""
    ai_protocol: str = ""
    data_dir: Path = Path("./data")
    cors_origins: str = "http://localhost:5173"
    max_upload_mb: PositiveInt = 20
    cloud_demo: bool = False
    demo_storage_mb: PositiveInt = 512
    demo_retention_hours: NonNegativeInt = 0
    demo_ai_daily: NonNegativeInt = 100
    demo_ai_per_minute: PositiveInt = 6
    demo_ai_concurrency: PositiveInt = 2

    model_config = SettingsConfigDict(
        env_file=Path.cwd() / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def resource_dir(self) -> Path:
        """Root for read-only resources in a source checkout or a frozen build."""
        return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))

    @property
    def static_dir(self) -> Path:
        return self.resource_dir / "app" / "static"

    @property
    def seed_data_dir(self) -> Path:
        return self.resource_dir / "seed_data"

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse comma-separated CORS origins into a clean list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def uploads_dir(self) -> Path:
        """Directory storing uploaded CSV files."""
        return self.data_dir / "uploads"

    @property
    def history_db_path(self) -> Path:
        """SQLite database path for diagnosis history."""
        return self.data_dir / "history.db"


def load_settings() -> Settings:
    if not getattr(sys, "frozen", False):
        return Settings()

    current_dir = Path.cwd()
    executable_dir = Path(sys.executable).parent
    repo_root = executable_dir.parent.parent
    in_checkout = (
        executable_dir.parent.name == "backend"
        and (executable_dir.parent / "launcher.py").is_file()
    )
    default_home = repo_root if in_checkout else (
        Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "AmpScope AI"
    )
    if sys.platform == "darwin" and not in_checkout:
        default_home = Path.home() / "Library/Application Support/AmpScope AI"
    if sys.platform.startswith("linux") and not in_checkout:
        root = Path(os.environ.get("XDG_DATA_HOME", ""))
        default_home = (root if root.is_absolute() else Path.home() / ".local/share") / "ampscope-ai"
    candidates = (current_dir, default_home, executable_dir)
    env_file = next((path / ".env" for path in candidates if (path / ".env").is_file()), None)
    config = Settings(_env_file=env_file)
    if "data_dir" in config.model_fields_set:
        if not config.data_dir.is_absolute():
            base = current_dir if "DATA_DIR" in os.environ or env_file is None else env_file.parent
            config.data_dir = base / config.data_dir
        return config

    default_data = default_home / "data"
    legacy_data = executable_dir / "data"
    legacy_history = (legacy_data / "history.db").is_file()
    default_history = (default_data / "history.db").is_file()
    use_legacy = (legacy_history and not default_history) or (
        legacy_data.is_dir() and not default_data.exists()
    )
    if use_legacy:
        config.data_dir = legacy_data
    else:
        config.data_dir = default_data
    return config


settings = load_settings()
