"""DEV, SEN, TEL and EVT REST flows."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone


def _iso(moment: datetime) -> str:
    return moment.isoformat().replace("+00:00", "Z")


def test_device_and_sensor_crud(client, auth_headers):
    device = client.post(
        "/api/v1/devices",
        headers=auth_headers,
        json={"code": "DEV-TEST-01", "name": "Turbina de prueba"},
    )
    assert device.status_code == 201, device.text
    device_id = device.json()["data"]["id"]

    duplicate = client.post(
        "/api/v1/devices",
        headers=auth_headers,
        json={"code": "DEV-TEST-01", "name": "Duplicado"},
    )
    assert duplicate.status_code == 409

    sensor = client.post(
        "/api/v1/sensors",
        headers=auth_headers,
        json={
            "device_id": device_id,
            "code": "SEN-TEST-01",
            "name": "Sensor de prueba",
            "measurement_type": "flow",
            "unit": "m3/s",
        },
    )
    assert sensor.status_code == 201, sensor.text
    sensor_id = sensor.json()["data"]["id"]

    unknown_device = client.post(
        "/api/v1/sensors",
        headers=auth_headers,
        json={
            "device_id": str(uuid.uuid4()),
            "code": "SEN-X",
            "name": "X",
            "measurement_type": "flow",
            "unit": "m3/s",
        },
    )
    assert unknown_device.status_code == 404

    filtered = client.get(
        f"/api/v1/sensors?device_id={device_id}", headers=auth_headers
    )
    assert filtered.status_code == 200
    assert filtered.json()["page"]["total"] == 1

    patched = client.patch(
        f"/api/v1/devices/{device_id}",
        headers=auth_headers,
        json={"status": "maintenance", "description": "En revisión"},
    )
    assert patched.status_code == 200
    assert patched.json()["data"]["status"] == "maintenance"

    sensor_patch = client.patch(
        f"/api/v1/sensors/{sensor_id}",
        headers=auth_headers,
        json={"name": "Sensor renombrado"},
    )
    assert sensor_patch.status_code == 200
    assert sensor_patch.json()["data"]["name"] == "Sensor renombrado"

    missing = client.get(f"/api/v1/devices/{uuid.uuid4()}", headers=auth_headers)
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "NOT_FOUND"


def test_telemetry_batch_idempotency_and_validation(client, auth_headers, demo_sensor):
    now = datetime.now(timezone.utc)
    payload = {
        "measurements": [
            {
                "sensor_id": demo_sensor["id"],
                "observed_at": _iso(now),
                "value": 12.5,
                "unit": demo_sensor["unit"],
                "source_id": "test:1",
                "sequence": 1,
            }
        ]
    }
    first = client.post(
        "/api/v1/telemetry/measurements:batch", headers=auth_headers, json=payload
    )
    assert first.status_code == 202, first.text
    assert first.json()["data"]["accepted"] == 1
    assert first.json()["data"]["duplicates"] == 0

    second = client.post(
        "/api/v1/telemetry/measurements:batch", headers=auth_headers, json=payload
    )
    assert second.status_code == 202
    assert second.json()["data"]["accepted"] == 0
    assert second.json()["data"]["duplicates"] == 1

    # The same key repeated inside one batch must be counted once, not inserted
    # twice and not converted into a 500 by the unique constraint.
    in_batch = {
        "measurements": [
            {
                "sensor_id": demo_sensor["id"],
                "observed_at": _iso(now),
                "value": 1.0,
                "unit": demo_sensor["unit"],
                "source_id": "test:duplicate-in-batch",
            },
            {
                "sensor_id": demo_sensor["id"],
                "observed_at": _iso(now + timedelta(seconds=1)),
                "value": 2.0,
                "unit": demo_sensor["unit"],
                "source_id": "test:duplicate-in-batch",
            },
        ]
    }
    duplicated = client.post(
        "/api/v1/telemetry/measurements:batch", headers=auth_headers, json=in_batch
    )
    assert duplicated.status_code == 202, duplicated.text
    assert duplicated.json()["data"]["accepted"] == 1
    assert duplicated.json()["data"]["duplicates"] == 1

    wrong_unit = {
        "measurements": [
            {
                "sensor_id": demo_sensor["id"],
                "observed_at": _iso(now + timedelta(seconds=1)),
                "value": 1.0,
                "unit": "litros",
                "source_id": "test:2",
            }
        ]
    }
    # Validation is per record: the batch is processed and the bad record is
    # rejected individually with its reason (no whole-batch 422).
    rejected = client.post(
        "/api/v1/telemetry/measurements:batch", headers=auth_headers, json=wrong_unit
    )
    assert rejected.status_code == 202, rejected.text
    rejected_data = rejected.json()["data"]
    assert rejected_data["accepted"] == 0
    assert rejected_data["rejected"] == 1
    assert rejected_data["rejections"][0]["code"] == "UNIT_MISMATCH"
    assert rejected_data["rejections"][0]["index"] == 0

    infinite = (
        '{"measurements":[{"sensor_id":"%s","observed_at":"%s","value":Infinity,'
        '"unit":"%s","source_id":"test:inf"}]}'
        % (demo_sensor["id"], _iso(now), demo_sensor["unit"])
    )
    infinite_response = client.post(
        "/api/v1/telemetry/measurements:batch",
        headers={**auth_headers, "Content-Type": "application/json"},
        content=infinite,
    )
    assert infinite_response.status_code == 202, infinite_response.text
    assert infinite_response.json()["data"]["rejected"] == 1
    assert infinite_response.json()["data"]["rejections"][0]["code"] == "INVALID_RECORD"

    listed = client.get(
        f"/api/v1/telemetry/measurements?sensor_id={demo_sensor['id']}",
        headers=auth_headers,
    )
    assert listed.status_code == 200
    assert listed.json()["page"]["total"] == 2

    measurement_id = first.json()["data"]["measurement_ids"][0]
    single = client.get(
        f"/api/v1/telemetry/measurements/{measurement_id}", headers=auth_headers
    )
    assert single.status_code == 200
    assert single.json()["data"]["source_id"] == "test:1"

    invalid_range = client.get(
        "/api/v1/telemetry/measurements?from=2026-02-01T00:00:00Z&to=2026-01-01T00:00:00Z",
        headers=auth_headers,
    )
    assert invalid_range.status_code == 422


def test_events_create_filter_and_metadata_limit(client, auth_headers):
    device_id = client.get("/api/v1/devices", headers=auth_headers).json()["data"][0]["id"]
    now = datetime.now(timezone.utc)
    created = client.post(
        "/api/v1/events",
        headers=auth_headers,
        json={
            "event_type": "login_anomalo",
            "occurred_at": _iso(now),
            "severity": "high",
            "description": "Evento simulado de prueba",
            "device_id": device_id,
            "metadata": {"origen": "prueba"},
        },
    )
    assert created.status_code == 201, created.text
    event = created.json()["data"]
    assert event["metadata"] == {"origen": "prueba"}
    assert event["created_by"]

    listed = client.get(
        "/api/v1/events?event_type=login_anomalo&severity=high", headers=auth_headers
    )
    assert listed.status_code == 200
    assert listed.json()["page"]["total"] == 1

    fetched = client.get(f"/api/v1/events/{event['id']}", headers=auth_headers)
    assert fetched.status_code == 200
    assert fetched.json()["data"]["id"] == event["id"]

    too_big = client.post(
        "/api/v1/events",
        headers=auth_headers,
        json={
            "event_type": "grande",
            "occurred_at": _iso(now),
            "severity": "low",
            "description": "Metadatos grandes",
            "metadata": {"blob": "x" * (17 * 1024)},
        },
    )
    assert too_big.status_code == 422

    bad_device = client.post(
        "/api/v1/events",
        headers=auth_headers,
        json={
            "event_type": "sin dispositivo",
            "occurred_at": _iso(now),
            "severity": "low",
            "description": "Referencia inexistente",
            "device_id": str(uuid.uuid4()),
        },
    )
    assert bad_device.status_code == 422
