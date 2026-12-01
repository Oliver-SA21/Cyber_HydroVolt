"""Technical emitters, outbox recovery, report recovery and optional MongoDB."""

from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timedelta, timezone
from importlib.util import find_spec
from types import SimpleNamespace

from sqlalchemy import select

from backend.config import Settings
from backend.models import OutboxMessage, Report, User
from backend.mongodb import MongoDocumentStore, build_analysis_document
from backend.services.outbox import dispatch_once
from backend.services.reports import process_queued_reports, recover_reports

from .conftest import EMITTER_CODE, EMITTER_KEY


def _iso(moment: datetime) -> str:
    return moment.isoformat().replace("+00:00", "Z")


class _FakeManager:
    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.calls: list[tuple[str, dict, str | None]] = []

    async def broadcast(self, event_type, payload, event_id=None):
        self.calls.append((event_type, payload, event_id))
        if self.fail:
            raise RuntimeError("socket unavailable")


def test_emitter_ingests_telemetry_with_minimal_scope(client, emitter_headers, demo_sensor):
    now = datetime.now(timezone.utc)
    payload = {
        "measurements": [
            {
                "sensor_id": demo_sensor["id"],
                "observed_at": _iso(now),
                "value": 10.0,
                "unit": demo_sensor["unit"],
                "source_id": f"{EMITTER_CODE}:1",
            }
        ]
    }
    accepted = client.post(
        "/api/v1/telemetry/measurements:batch",
        headers=emitter_headers,
        json=payload,
    )
    assert accepted.status_code == 202, accepted.text
    assert accepted.json()["data"]["accepted"] == 1

    wrong_key = client.post(
        "/api/v1/telemetry/measurements:batch",
        headers={"X-Emitter-Token": f"{EMITTER_CODE}.incorrecta"},
        json={**payload, "measurements": [{**payload["measurements"][0], "source_id": f"{EMITTER_CODE}:2"}]},
    )
    assert wrong_key.status_code == 401

    wrong_prefix = client.post(
        "/api/v1/telemetry/measurements:batch",
        headers=emitter_headers,
        json={
            "measurements": [
                {
                    **payload["measurements"][0],
                    "source_id": "otro-emisor:1",
                }
            ]
        },
    )
    # The prefix control is kept, but it now rejects only the offending record.
    assert wrong_prefix.status_code == 202, wrong_prefix.text
    assert wrong_prefix.json()["data"]["accepted"] == 0
    assert wrong_prefix.json()["data"]["rejected"] == 1
    assert wrong_prefix.json()["data"]["rejections"][0]["code"] == "SOURCE_PREFIX_FORBIDDEN"

    # A technical emitter cannot use user-only read endpoints.
    client.cookies.clear()
    assert client.get("/api/v1/alerts", headers=emitter_headers).status_code == 401


def test_admin_tic_cannot_write_telemetry(client, auth_headers, demo_sensor):
    created = client.post(
        "/api/v1/users",
        headers=auth_headers,
        json={
            "username": "tic-writer",
            "password": "TicWriterPassw0rd!",
            "display_name": "TIC escritura",
            "roles": ["admin_tic"],
        },
    )
    assert created.status_code == 201, created.text
    login = client.post(
        "/api/v1/auth/token",
        json={"username": "tic-writer", "password": "TicWriterPassw0rd!"},
    )
    token = login.json()["data"]["access_token"]
    response = client.post(
        "/api/v1/telemetry/measurements:batch",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "measurements": [
                {
                    "sensor_id": demo_sensor["id"],
                    "observed_at": _iso(datetime.now(timezone.utc)),
                    "value": 1.0,
                    "unit": demo_sensor["unit"],
                    "source_id": "tic:1",
                }
            ]
        },
    )
    assert response.status_code == 403


def test_outbox_uses_stable_event_id_and_retries(client):
    factory = client.app.state.session_factory
    manager = _FakeManager()
    original = client.app.state.ws_manager
    client.app.state.ws_manager = manager
    try:
        with factory() as db:
            row = OutboxMessage(
                event_type="alert.created",
                aggregate_id=uuid.uuid4(),
                payload={"alert": {"id": "x"}},
            )
            db.add(row)
            db.commit()
            db.refresh(row)
            row_id = row.id

        assert asyncio.run(dispatch_once(client.app)) == 1
        assert manager.calls[0][2] == str(row_id)

        with factory() as db:
            stored = db.get(OutboxMessage, row_id)
            assert stored.published_at is not None
            assert stored.attempts == 1
    finally:
        client.app.state.ws_manager = original

    failing = _FakeManager(fail=True)
    client.app.state.ws_manager = failing
    try:
        with factory() as db:
            row = OutboxMessage(
                event_type="alert.created",
                aggregate_id=uuid.uuid4(),
                payload={"alert": {"id": "y"}},
            )
            db.add(row)
            db.commit()
            db.refresh(row)
            row_id = row.id

        assert asyncio.run(dispatch_once(client.app)) == 0
        with factory() as db:
            stored = db.get(OutboxMessage, row_id)
            assert stored.published_at is None
            assert stored.attempts == 1
            assert stored.available_at is not None
            available_at = stored.available_at
            if available_at.tzinfo is None:
                available_at = available_at.replace(tzinfo=timezone.utc)
            assert available_at > datetime.now(timezone.utc)
            assert "socket unavailable" in (stored.last_error or "")
    finally:
        client.app.state.ws_manager = original


def test_report_recovery_requeues_and_processes(client):
    factory = client.app.state.session_factory
    now = datetime.now(timezone.utc)
    with factory() as db:
        admin = db.scalar(select(User).where(User.username == "admin"))
        report = Report(
            report_type="telemetry",
            status="running",
            parameters={
                "from": _iso(now - timedelta(hours=1)),
                "to": _iso(now + timedelta(hours=1)),
                "filters": {},
            },
            format="json",
            created_by=admin.id,
        )
        db.add(report)
        db.commit()
        report_id = report.id

    assert recover_reports(factory) == 1
    with factory() as db:
        assert db.get(Report, report_id).status == "queued"

    assert process_queued_reports(factory) == 1
    with factory() as db:
        stored = db.get(Report, report_id)
        assert stored.status == "completed"
        assert stored.result["row_count"] == 0


def test_mongodb_is_disabled_without_uri_and_document_references_relational_ids():
    now = datetime.now(timezone.utc)
    sensor_id = uuid.uuid4()
    device_id = uuid.uuid4()
    anomaly = SimpleNamespace(
        id=uuid.uuid4(),
        detector="robust_zscore",
        model_version="1",
        score=4.2,
        detected_at=now,
    )
    measurement = SimpleNamespace(
        id=uuid.uuid4(),
        sensor_id=sensor_id,
        observed_at=now,
        value=12.5,
        unit="m3/s",
    )
    sensor = SimpleNamespace(device_id=device_id)

    document = build_analysis_document(
        anomaly,
        measurement,
        sensor,
        {"samples": 10, "median": 12.0, "mad": 0.2, "threshold": 3.5},
    )
    assert document["anomaly_id"] == str(anomaly.id)
    assert document["measurement_id"] == str(measurement.id)
    assert document["sensor_id"] == str(sensor_id)
    assert document["device_id"] == str(device_id)
    assert document["context"]["samples"] == 10

    store = MongoDocumentStore(Settings(mongodb_uri=""))
    assert store.enabled is False
    assert asyncio.run(store.save_analysis_context(document)) is False
    asyncio.run(store.close())

    # A URI alone is not enough: without the optional driver the store must
    # stay disabled so the API does not log one warning per anomaly.
    with_uri = MongoDocumentStore(Settings(mongodb_uri="mongodb://localhost:27017"))
    assert with_uri.enabled is (find_spec("pymongo") is not None)
    asyncio.run(with_uri.close())

