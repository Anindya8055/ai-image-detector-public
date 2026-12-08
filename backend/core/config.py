"""Application configuration loaded from environment variables / .env file."""
from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Repo root is two levels up from this file (backend/core/config.py -> backend -> root)
BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(BASE_DIR / "backend" / ".env"), extra="ignore")

    UPLOAD_DIR: str = "backend/uploads"
    THUMBNAIL_DIR: str = "backend/thumbnails"
    DATABASE_URL: str = "sqlite:///backend/database/detector.db"
    MAX_UPLOAD_SIZE_MB: int = 20
    ALLOWED_EXTENSIONS: str = "jpg,jpeg,png,webp,tiff"
    MODEL_CACHE_DIR: str = "backend/weights"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    # Primary: SigLIP-based, trained on 120k AI/human images, ~99.2% reported test accuracy.
    HF_MODEL_NAME: str = "Ateeqq/ai-vs-human-image-detector"
    # Secondary: diffusion/SDXL-specialist, catches generators the primary may miss.
    HF_MODEL_NAME_SECONDARY: str = "Organika/sdxl-detector"
    # Optional: a locally fine-tuned checkpoint (e.g. SwinV2 trained on OpenFake in Colab).
    # Point this at a directory under backend/weights/ or a HF repo id. When set and loadable
    # it becomes the highest-weighted detector, since it is tuned for your own data.
    HF_MODEL_NAME_CUSTOM: str = ""
    FACE_CONSISTENCY_ENABLED: bool = True
    RATE_LIMIT_PER_MINUTE: int = 30
    LOG_DIR: str = "backend/logs"

    @property
    def allowed_extensions_list(self) -> list[str]:
        return [ext.strip().lower().lstrip(".") for ext in self.ALLOWED_EXTENSIONS.split(",") if ext.strip()]

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def max_upload_size_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    def resolve(self, relative: str) -> Path:
        """Resolve a path relative to the repo root, returning an absolute Path."""
        p = Path(relative)
        return p if p.is_absolute() else (BASE_DIR / relative)


settings = Settings()

# Ensure runtime directories exist.
for _dir in (settings.UPLOAD_DIR, settings.THUMBNAIL_DIR, settings.MODEL_CACHE_DIR, settings.LOG_DIR):
    settings.resolve(_dir).mkdir(parents=True, exist_ok=True)
settings.resolve("backend/database").mkdir(parents=True, exist_ok=True)
