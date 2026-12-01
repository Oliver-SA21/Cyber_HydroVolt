"""Shared pytest fixtures: in-memory SQLite, seeded admin and demo catalog."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend.config import Settings
from backend.main import create_app

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "AdminPassw0rd!Demo"
EMITTER_CODE = "sim-bot"
EMITTER_KEY = "EmitterSecret-0123456789abcdef"


@pytest.fixture()
def settings(tmp_path) -> Settings:
    return Settings(
        database_url="sqlite+pysqlite://",
        jwt_secret="test-secret-0123456789abcdef0123456789abcdef",
        jwt_issuer="cyber-hydrovolt",
        jwt_audience="cyber-hydrovolt-api",
        auto_create_tables=True,
        seed_admin_username=ADMIN_USERNAME,
        seed_admin_password=ADMIN_PASSWORD,
        seed_demo_catalog=True,
        seed_emitter_code=EMITTER_CODE,
        seed_emitter_key=EMITTER_KEY,
        outbox_publisher_enabled=False,
        report_worker_enabled=False,
        # The telemetry spool never writes inside the repository during tests.
        telemetry_spool_dir=str(tmp_path / "spool"),
        telemetry_spool_worker_enabled=False,
        telemetry_spool_min_free_bytes=0,
    )


@pytest.fixture()
def client(settings: Settings):
    app = create_app(settings)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def auth_headers(client: TestClient) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/token",
        json={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD},
    )
    assert response.status_code == 200, response.text
    token = response.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def demo_sensor(client: TestClient, auth_headers: dict[str, str]) -> dict:
    response = client.get("/api/v1/sensors", headers=auth_headers)
    assert response.status_code == 200
    return response.json()["data"][0]


@pytest.fixture()
def emitter_headers() -> dict[str, str]:
    return {"X-Emitter-Token": f"{EMITTER_CODE}.{EMITTER_KEY}"}
