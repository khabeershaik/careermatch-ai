"""Application configuration loaded from environment variables."""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PLACEHOLDER_KEYS = {
    "",
    "your_gemini_api_key_here",
    "your_actual_key",
}


class Settings(BaseSettings):
    """Central settings object. Secrets are read from .env, never hardcoded."""

    app_name: str = "CareerMatch AI API"
    app_env: str = "development"
    frontend_origin: str = "http://localhost:5173"
    database_url: str = "sqlite:///./careermatch.db"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    gemini_timeout_seconds: int = 45
    max_pdf_size_bytes: int = 5 * 1024 * 1024  # 5 MB
    min_job_description_length: int = 50

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins(self) -> list[str]:
        """Support single or comma-separated frontend origins from FRONTEND_ORIGIN."""
        return [
            origin.strip()
            for origin in self.frontend_origin.split(",")
            if origin.strip()
        ]

    @property
    def is_gemini_configured(self) -> bool:
        """True when a non-placeholder GEMINI_API_KEY is present."""
        return self.gemini_api_key.strip() not in PLACEHOLDER_KEYS


settings = Settings()
