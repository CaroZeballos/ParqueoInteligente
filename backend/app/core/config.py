from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Parkeooo API"
    app_env: str = "development"
    debug: bool = False
    api_prefix: str = "/api"
    database_url: str = "postgresql+psycopg://parkeooo:parkeooo@localhost:5432/parkeooo"
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]
    sensor_reading_fresh_seconds: int = 30
    max_sensor_distance_cm: float = 500.0
    max_clock_skew_seconds: int = 300
    statistics_timezone: str = "America/La_Paz"
    auth_secret_key: str = "parkeooo-dev-secret-cambia-en-produccion"
    auth_token_ttl_seconds: int = 86400

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("api_prefix")
    @classmethod
    def validate_api_prefix(cls, value: str) -> str:
        if not value.startswith("/"):
            raise ValueError("API_PREFIX debe comenzar con /")
        return value.rstrip("/")


@lru_cache
def get_settings() -> Settings:
    return Settings()
