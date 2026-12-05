import sys
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env files."""

    moonshot_api_key: str = ""
    kimi_base_url: str = "https://api.moonshot.cn/v1"
    kimi_model: str = "kimi-k2-turbo-preview"
    data_dir: Path = Path("./data")
    cors_origins: str = "http://localhost:5173"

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


settings = Settings()
