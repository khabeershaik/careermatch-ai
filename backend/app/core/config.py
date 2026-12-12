"""Application configuration loaded from environment variables."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central settings object. Secrets are read from .env, never hardcoded."""

    app_name: str = "CareerMatch AI API"
    app_env: str = "development"
    frontend_origin: str = "http://localhost:5173"
    database_url: str = "sqlite:///./careermatch.db"
    gemini_api_key: str = ""
    max_pdf_size_bytes: int = 5 * 1024 * 1024  # 5 MB
    min_job_description_length: int = 50

    model_config = SettingsConfigDict(
        env_file=".env",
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


settings = Settings()
