from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_ORIGINS = [
    "https://kaniportfolio.site",
    "https://www.kaniportfolio.site",
    "https://kaniportfoliosite.vercel.app",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    app_name: str = "Portfolio Backend"
    environment: str = "development"
    port: int = 8081

    # Gmail / SMTP configuration
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    email_to: str = ""
    email_from: str = ""

    # Comma-separated CORS origins override (optional)
    allowed_origins: str = ""

    # Security settings
    rate_limit_max_requests: int = 5
    rate_limit_window_seconds: int = 60
    max_request_bytes: int = 16384  # 16 KB
    enable_docs: bool | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins(self) -> List[str]:
        if self.allowed_origins.strip():
            return [
                origin.strip().rstrip("/")
                for origin in self.allowed_origins.split(",")
                if origin.strip()
            ]
        return DEFAULT_ORIGINS

    @property
    def docs_enabled(self) -> bool:
        if self.enable_docs is not None:
            return self.enable_docs
        return self.environment.lower() != "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
