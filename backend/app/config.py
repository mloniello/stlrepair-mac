"""Application configuration and paths."""

from pathlib import Path

from pydantic_settings import BaseSettings

from app.paths import data_dir as resolve_data_dir


class Settings(BaseSettings):
    """Runtime settings for the mesh repair API."""

    host: str = "127.0.0.1"
    port: int = 8765

    # User data (LOCALAPPDATA when packaged, backend/data in dev).
    data_dir: Path = resolve_data_dir()
    max_upload_bytes: int = 512 * 1024 * 1024  # 512 MB per file

    class Config:
        env_prefix = "STL_REPAIR_"


settings = Settings()
settings.data_dir.mkdir(parents=True, exist_ok=True)
(settings.data_dir / "uploads").mkdir(exist_ok=True)
(settings.data_dir / "repaired").mkdir(exist_ok=True)
(settings.data_dir / "presets").mkdir(exist_ok=True)
