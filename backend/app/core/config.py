"""Application configuration loaded from environment variables."""

from pathlib import Path
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PLACEHOLDER_KEYS = {
    "",
    "your_gemini_api_key_here",
    "your_actual_key",
}
PLACEHOLDER_SUPABASE_VALUES = {
    "",
    "https://your-project-ref.supabase.co",
    "your_supabase_jwt_secret_here",
}


class Settings(BaseSettings):
    """Central settings object. Secrets are read from .env, never hardcoded."""

    app_name: str = "CareerMatch AI API"
    app_env: str = "development"
    frontend_origin: str = "http://localhost:5173"
    database_url: str = "sqlite:///./careermatch.db"
    auto_init_db: bool = True
    db_pool_size: int = 5
    db_max_overflow: int = 5
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    gemini_timeout_seconds: int = 45
    supabase_url: str = ""
    supabase_jwt_secret: str = ""
    supabase_jwt_audience: str = "authenticated"
    max_pdf_size_bytes: int = 5 * 1024 * 1024  # 5 MB
    max_resume_filename_length: int = 255
    max_job_role_length: int = 255
    min_job_description_length: int = 50
    max_job_description_length: int = 20_000

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("database_url")
    @classmethod
    def _validate_database_url(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("DATABASE_URL cannot be empty.")
        return cleaned

    @field_validator("db_pool_size")
    @classmethod
    def _validate_pool_size(cls, value: int) -> int:
        if value < 1:
            raise ValueError("DB_POOL_SIZE must be at least 1.")
        return value

    @field_validator("db_max_overflow")
    @classmethod
    def _validate_max_overflow(cls, value: int) -> int:
        if value < 0:
            raise ValueError("DB_MAX_OVERFLOW cannot be negative.")
        return value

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

    @property
    def is_supabase_url_configured(self) -> bool:
        """True when a non-placeholder SUPABASE_URL is present."""
        return self.supabase_url.strip() not in PLACEHOLDER_SUPABASE_VALUES

    @property
    def is_supabase_jwt_secret_configured(self) -> bool:
        """True when an optional legacy SUPABASE_JWT_SECRET is explicitly set."""
        return self.supabase_jwt_secret.strip() not in PLACEHOLDER_SUPABASE_VALUES

    @property
    def supabase_issuer(self) -> str:
        """Expected JWT 'iss' claim for Supabase Auth tokens."""
        return f"{self.supabase_url.strip().rstrip('/')}/auth/v1"

    @property
    def supabase_jwks_url(self) -> str:
        """JWKS endpoint URL used to verify asymmetric Supabase JWT signatures."""
        return f"{self.supabase_issuer}/.well-known/jwks.json"


settings = Settings()
