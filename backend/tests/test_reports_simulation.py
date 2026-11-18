"""REP-01 to REP-04 and SIM-01 to SIM-03."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone


def _iso(moment: datetime) -> str:
    return moment.isoformat().replace("+00:00", "Z")


def _seed_measurement(client, headers, sensor):
    now = datetime.now(timezone.utc)
    response = client.post(
        "/api/v1/telemetry/measurements:batch",
        headers=headers,
        json={
            "measurements": [
                {
                    "sensor_id": sensor["id"],
                    "observed_at": _iso(now),
                    "value": 33.3,
                    "unit": sensor["unit"],
                    "source_id": "report:1",
                }
            ]
        },
    )
    assert response.status_code == 202, response.text
    return now


def _range() -> dict[str, str]:
    now = datetime.now(timezone.utc)
    return {"from": _iso(now - timedelta(hours=1)), "to": _iso(now + timedelta(hours=1))}


def test_json_and_csv_reports(client, auth_headers, demo_sensor):
    _seed_measurement(client, auth_headers, demo_sensor)

    created = client.post(
        "/api/v1/reports",
        headers=auth_headers,
        json={"report_type": "telemetry", **_range(), "format": "json"},
    )
    assert created.status_code == 202, created.text
    report = created.json()["data"]
    assert report["report_type"] == "telemetry"

    fetched = client.get(f"/api/v1/reports/{report['id']}", headers=auth_headers)
    assert fetched.status_code == 200
    assert fetched.json()["data"]["status"] == "completed"

    content = client.get(
        f"/api/v1/reports/{report['id']}/content", headers=auth_headers
    )
    assert content.status_code == 200
    assert content.headers["content-type"].startswith("application/json")
    assert content.json()["data"]["row_count"] == 1
    assert content.json()["data"]["rows"][0]["value"] == 33.3

    csv_report = client.post(
        "/api/v1/reports",
        headers=auth_headers,
        json={"report_type": "telemetry", **_range(), "format": "csv"},
    )
    assert csv_report.status_code == 202
    csv_id = csv_report.json()["data"]["id"]
    csv_content = client.get(
        f"/api/v1/reports/{csv_id}/content", headers=auth_headers
    )
    assert csv_content.status_code == 200
    assert csv_content.headers["content-type"].startswith("text/csv")
    assert "value" in csv_content.text
    assert "33.3" in csv_content.text

    listed = client.get("/api/v1/reports", headers=auth_headers)
    assert listed.status_code == 200
    assert listed.json()["page"]["total"] == 2

    pdf = client.post(
        "/api/v1/reports",
        headers=auth_headers,
        json={"report_type": "telemetry", **_range(), "format": "pdf"},
    )
    assert pdf.status_code == 422

    invalid_range = client.post(
        "/api/v1/reports",
        headers=auth_headers,
        json={
            "report_type": "telemetry",
            "from": _iso(datetime.now(timezone.utc)),
            "to": _iso(datetime.now(timezone.utc) - timedelta(days=1)),
        },
    )
    assert invalid_range.status_code == 422


def test_simulation_lifecycle(client, auth_headers):
    state = client.get("/api/v1/simulation", headers=auth_headers)
    assert state.status_code == 200
    assert state.json()["data"]["status"] == "stopped"

    started = client.post(
        "/api/v1/simulation/start",
        headers=auth_headers,
        json={"interval_ms": 1000},
    )
    assert started.status_code == 202, started.text
    assert started.json()["data"]["enabled"] is True
    assert started.json()["data"]["status"] == "running"

    again = client.post(
        "/api/v1/simulation/start", headers=auth_headers, json={"interval_ms": 1000}
    )
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "SIMULATION_ALREADY_RUNNING"

    stopped = client.post("/api/v1/simulation/stop", headers=auth_headers)
    assert stopped.status_code == 200
    assert stopped.json()["data"]["status"] == "stopped"
    assert stopped.json()["data"]["enabled"] is False

    stopped_again = client.post("/api/v1/simulation/stop", headers=auth_headers)
    assert stopped_again.status_code == 200
    assert stopped_again.json()["data"]["status"] == "stopped"

    # The contract marks the request body as optional.
    without_body = client.post("/api/v1/simulation/start", headers=auth_headers)
    assert without_body.status_code == 202, without_body.text
    assert without_body.json()["data"]["status"] == "running"
    client.post("/api/v1/simulation/stop", headers=auth_headers)
