
"""Application settings loaded from environment variables."""

from __future__ import annotations

import secrets

from pydantic import PrivateAttr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration.

    All variables use the ``CHV_`` prefix, for example ``CHV_DATABASE_URL``.
    Secrets are never committed; ``jwt_secret`` is generated in memory when it
    is not provided. The ephemeral development secret remains stable during
    the lifetime of this Settings instance.
    """

    model_config = SettingsConfigDict(env_file=".env", env_prefix="CHV_", extra="ignore")

    _ephemeral_jwt_secret: str = PrivateAttr(
        default_factory=lambda: secrets.token_urlsafe(48)
    )

    app_name: str = "Cyber-HydroVolt API"
    environment: str = "development"
    # Host/database only: credentials must come from CHV_DATABASE_URL or the
    # environment (RNF-06). Without a username, psycopg uses the OS account,
    # which is the expected behaviour for a local development database.
    database_url: str = "postgresql+psycopg://localhost:5432/cyber_hydrovolt"
    sql_echo: bool = False

    # Alembic is the authoritative schema manager. Table auto-creation stays
    # available for tests and throwaway local databases, but is disabled by
    # default so a real deployment cannot silently drift from the migrations.
    auto_create_tables: bool = False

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
    outbox_batch_size: int = 100
    outbox_max_backoff_seconds: float = 60.0
    simulation_default_interval_ms: int = 5000

    report_worker_enabled: bool = True
    report_poll_seconds: float = 2.0

    # Local durable buffer for telemetry records that were validated but could
    # not be persisted because PostgreSQL was temporarily unavailable. It is
    # not a database and it never replaces PostgreSQL; see telemetry_spool.py.
    telemetry_spool_enabled: bool = True
    telemetry_spool_worker_enabled: bool = True
    telemetry_spool_dir: str = ".chv-spool"
    telemetry_spool_replay_seconds: float = 5.0
    telemetry_spool_max_attempts: int = 10
    telemetry_spool_log_rejected: bool = True

    # Growth control. Appends are refused (and reported as SPOOL_FULL) when any
    # of these limits would be exceeded; nothing already stored is discarded.
    telemetry_spool_max_bytes: int = 64 * 1024 * 1024
    telemetry_spool_max_records: int = 100_000
    telemetry_spool_min_free_bytes: int = 64 * 1024 * 1024

    # MongoDB is complementary and optional. Empty URI keeps it disabled; the
    # API never falls back to MongoDB for relational data.
    mongodb_uri: str = ""
    mongodb_database: str = "cyber_hydrovolt"
    mongodb_analysis_collection: str = "analysis_contexts"

    seed_admin_username: str | None = None
    seed_admin_password: str | None = None
    seed_demo_catalog: bool = True
    seed_emitter_code: str | None = None
    seed_emitter_key: str | None = None
    seed_emitter_name: str = "Emisor técnico local"

    # Detector settings: documented as provisional, not an approved physical threshold.
    anomaly_min_samples: int = 5
    anomaly_window: int = 50
    anomaly_score_threshold: float = 3.5

    def resolved_jwt_secret(self) -> str:
        if self.jwt_secret:
            return self.jwt_secret

        # Stable ephemeral key for this Settings instance.
        return self._ephemeral_jwt_secret

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]
