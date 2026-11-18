"""Application settings loaded from environment variables."""

from __future__ import annotations

import secrets

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration.

    All variables use the ``CHV_`` prefix, for example ``CHV_DATABASE_URL``.
    Secrets are never committed; ``jwt_secret`` is generated in memory when it
    is not provided, which invalidates tokens on restart (acceptable for local
    development and tests).
    """

    model_config = SettingsConfigDict(env_file=".env", env_prefix="CHV_", extra="ignore")

    app_name: str = "Cyber-HydroVolt API"
    environment: str = "development"
    database_url: str = (
        "postgresql+psycopg://cyber_hydrovolt:cyber_hydrovolt@localhost:5432/cyber_hydrovolt"
    )
    sql_echo: bool = False
    auto_create_tables: bool = True

    jwt_secret: str = ""
    jwt_algorithm: str = "HS256"
    jwt_issuer: str = "cyber-hydrovolt"
    jwt_audience: str = "cyber-hydrovolt-api"
    access_token_minutes: int = 30
    cookie_name: str = "session"
    cookie_secure: bool = False

    cors_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:8080,http://127.0.0.1:8080"
    )
    outbox_publisher_enabled: bool = True
    outbox_poll_seconds: float = 0.5
    simulation_default_interval_ms: int = 5000

    seed_admin_username: str | None = None
    seed_admin_password: str | None = None
    seed_demo_catalog: bool = True

    # Detector settings: documented as provisional, not an approved physical threshold.
    anomaly_min_samples: int = 5
    anomaly_window: int = 50
    anomaly_score_threshold: float = 3.5

    def resolved_jwt_secret(self) -> str:
        if self.jwt_secret:
            return self.jwt_secret
        # Ephemeral development secret. Never reused across processes.
        return secrets.token_urlsafe(48)

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]
