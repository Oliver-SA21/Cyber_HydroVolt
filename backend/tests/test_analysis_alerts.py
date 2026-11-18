"""ANO and ALT flows: detector output, transitions, observations and history."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone


def _iso(moment: datetime) -> str:
    return moment.isoformat().replace("+00:00", "Z")


def _ingest(client, headers, sensor, value, index, base):
    response = client.post(
        "/api/v1/telemetry/measurements:batch",
        headers=headers,
        json={
            "measurements": [
                {
                    "sensor_id": sensor["id"],
                    "observed_at": _iso(base + timedelta(seconds=index)),
                    "value": value,
                    "unit": sensor["unit"],
                    "source_id": f"analysis:{index}",
                    "sequence": index,
                }
            ]
        },
    )
    assert response.status_code == 202, response.text
    return response.json()["data"]


def test_anomaly_detection_creates_alert_and_follow_up(client, auth_headers, demo_sensor):
    base = datetime.now(timezone.utc)
    for index in range(6):
        _ingest(client, auth_headers, demo_sensor, 50.0 + index * 0.01, index, base)

    # A large deviation after enough history must produce an anomaly and an alert.
    result = _ingest(client, auth_headers, demo_sensor, 500.0, 6, base)
    assert result["accepted"] == 1

    anomalies = client.get(
        f"/api/v1/anomalies?sensor_id={demo_sensor['id']}", headers=auth_headers
    )
    assert anomalies.status_code == 200
    assert anomalies.json()["page"]["total"] == 1
    anomaly = anomalies.json()["data"][0]
    assert anomaly["detector"] == "robust_zscore"
    assert anomaly["score"] > 3.5
    assert anomaly["measurement_id"] == result["measurement_ids"][0]

    anomaly_single = client.get(
        f"/api/v1/anomalies/{anomaly['id']}", headers=auth_headers
    )
    assert anomaly_single.status_code == 200

    alerts = client.get("/api/v1/alerts?status=pending", headers=auth_headers)
    assert alerts.status_code == 200
    assert alerts.json()["page"]["total"] == 1
    alert = alerts.json()["data"][0]
    assert alert["severity"] in {"low", "medium", "high", "critical"}
    assert alert["source_anomaly_id"] == anomaly["id"]

    # RF-26: only the approved transitions are accepted.
    invalid = client.patch(
        f"/api/v1/alerts/{alert['id']}",
        headers=auth_headers,
        json={"status": "attended"},
    )
    assert invalid.status_code == 409
    assert invalid.json()["error"]["code"] == "INVALID_TRANSITION"

    investigating = client.patch(
        f"/api/v1/alerts/{alert['id']}",
        headers=auth_headers,
        json={"status": "under_investigation", "resolution_note": "Revisando"},
    )
    assert investigating.status_code == 200
    assert investigating.json()["data"]["status"] == "under_investigation"

    attended = client.patch(
        f"/api/v1/alerts/{alert['id']}",
        headers=auth_headers,
        json={"status": "attended"},
    )
    assert attended.status_code == 200
    assert attended.json()["data"]["status"] == "attended"

    reopened = client.patch(
        f"/api/v1/alerts/{alert['id']}",
        headers=auth_headers,
        json={"status": "under_investigation"},
    )
    assert reopened.status_code == 200

    repeated = client.patch(
        f"/api/v1/alerts/{alert['id']}",
        headers=auth_headers,
        json={"status": "under_investigation"},
    )
    assert repeated.status_code == 409

    history = client.get(
        f"/api/v1/alerts/{alert['id']}/status-history", headers=auth_headers
    )
    assert history.status_code == 200
    changes = history.json()["data"]
    assert [item["previous_status"] for item in changes] == [
        "pending",
        "under_investigation",
        "attended",
    ]
    assert [item["new_status"] for item in changes] == [
        "under_investigation",
        "attended",
        "under_investigation",
    ]

    # RF-27: observations are independent and do not change the state.
    created = client.post(
        f"/api/v1/alerts/{alert['id']}/observations",
        headers=auth_headers,
        json={"content": "Se revisó la telemetría del sensor."},
    )
    assert created.status_code == 201, created.text
    observation = created.json()["data"]
    assert observation["author_id"]
    assert observation["content"] == "Se revisó la telemetría del sensor."

    listed = client.get(
        f"/api/v1/alerts/{alert['id']}/observations", headers=auth_headers
    )
    assert listed.status_code == 200
    assert listed.json()["page"]["total"] == 1

    unchanged = client.get(f"/api/v1/alerts/{alert['id']}", headers=auth_headers)
    assert unchanged.json()["data"]["status"] == "under_investigation"

    missing = client.get(
        f"/api/v1/alerts/00000000-0000-4000-8000-000000000000", headers=auth_headers
    )
    assert missing.status_code == 404
