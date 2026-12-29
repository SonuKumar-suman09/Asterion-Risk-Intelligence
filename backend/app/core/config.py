"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed runtime settings for the ASTERION API."""

    app_name: str = "ASTERION – Risk Intelligence Platform"
    app_version: str = "0.1.0"
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    database_url: str = (
        "postgresql+psycopg://asterion:asterion_dev_pw@localhost:5432/asterion_db"
    )
    jwt_secret_key: str = "dev-secret-key-change-in-production-min-32-bytes"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 480
    max_upload_mb: int = 25
    upload_dir: str = "uploads"
    storage_backend: str = "local"
    s3_bucket: str | None = None
    s3_prefix: str = "asterion-datasets"
    s3_endpoint_url: str | None = None
    initial_admin_email: str | None = None
    initial_admin_password: str | None = None
    initial_admin_full_name: str = "Asterion Administrator"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
