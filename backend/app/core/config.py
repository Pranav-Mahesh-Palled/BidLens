from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    app_name: str = "BidLens API"
    app_version: str = "1.0.0"
    app_env: str = "development"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    frontend_origin: str = "http://localhost:5173"
    max_upload_mb: int = 15
    max_combined_upload_mb: int = 25
    max_total_pages: int = 120
    max_extracted_chars: int = 250_000
    request_timeout_seconds: int = 60
    rate_limit_per_minute: int = 15
    trust_proxy_headers: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def max_combined_upload_bytes(self) -> int:
        return self.max_combined_upload_mb * 1024 * 1024

    @property
    def allowed_origins(self) -> list[str]:
        origins = [o.strip().rstrip("/") for o in self.frontend_origin.split(",") if o.strip()]
        if self.app_env.lower() != "production":
            for local_origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
                if local_origin not in origins:
                    origins.append(local_origin)
        return origins


@lru_cache
def get_settings() -> Settings:
    return Settings()
