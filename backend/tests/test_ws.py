"""WebSocket subscription, heartbeat and authentication."""

from __future__ import annotations

import pytest
from starlette.websockets import WebSocketDisconnect

from .conftest import ADMIN_PASSWORD, ADMIN_USERNAME


def test_websocket_requires_authentication(client):
    with pytest.raises(WebSocketDisconnect) as error:
        with client.websocket_connect("/api/v1/ws") as websocket:
            websocket.receive_json()
    assert error.value.code == 4401


def test_websocket_subscribe_and_ping(client, auth_headers):
    client.post(
        "/api/v1/auth/token",
        json={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD},
    )
    sensor_id = client.get("/api/v1/sensors", headers=auth_headers).json()["data"][0]["id"]
    with client.websocket_connect(
        "/api/v1/ws", subprotocols=["cyber-hydrovolt.v1"]
    ) as websocket:
        assert websocket.accepted_subprotocol == "cyber-hydrovolt.v1"
        websocket.send_json(
            {
                "type": "subscribe",
                "event_id": "7f1f5f6e-8f86-4a4d-9f6c-3f2f75a5a1a1",
                "timestamp": "2026-01-01T00:00:00Z",
                "data": {"channel": "alerts"},
            }
        )
        ack = websocket.receive_json()
        assert ack["type"] == "subscription.ack"
        assert ack["data"]["channel"] == "alerts"

        # WS-01: telemetry subscriptions must be scoped to a resource.
        websocket.send_json(
            {
                "type": "subscribe",
                "event_id": "7f1f5f6e-8f86-4a4d-9f6c-3f2f75a5a1b1",
                "timestamp": "2026-01-01T00:00:00Z",
                "data": {"channel": "telemetry"},
            }
        )
        assert websocket.receive_json()["data"]["code"] == "VALIDATION_ERROR"

        websocket.send_json(
            {
                "type": "subscribe",
                "event_id": "7f1f5f6e-8f86-4a4d-9f6c-3f2f75a5a1b2",
                "timestamp": "2026-01-01T00:00:00Z",
                "data": {"channel": "telemetry", "resource_id": sensor_id},
            }
        )
        assert websocket.receive_json()["type"] == "subscription.ack"

        # Base schema requires event_id for subscription commands.
        websocket.send_json(
            {
                "type": "subscribe",
                "timestamp": "2026-01-01T00:00:00Z",
                "data": {"channel": "alerts"},
            }
        )
        assert websocket.receive_json()["data"]["code"] == "VALIDATION_ERROR"

        websocket.send_json(
            {
                "type": "ping",
                "event_id": "7f1f5f6e-8f86-4a4d-9f6c-3f2f75a5a1a2",
                "timestamp": "2026-01-01T00:00:00Z",
                "data": {},
            }
        )
        pong = websocket.receive_json()
        assert pong["type"] == "pong"

        websocket.send_json(
            {
                "type": "subscribe",
                "event_id": "7f1f5f6e-8f86-4a4d-9f6c-3f2f75a5a1a3",
                "timestamp": "2026-01-01T00:00:00Z",
                "data": {"channel": "no-existe"},
            }
        )
        error = websocket.receive_json()
        assert error["type"] == "error"
        assert error["data"]["code"] == "VALIDATION_ERROR"
        assert error["event_id"] == "7f1f5f6e-8f86-4a4d-9f6c-3f2f75a5a1a3"

        websocket.send_json(
            {
                "type": "unsubscribe",
                "event_id": "7f1f5f6e-8f86-4a4d-9f6c-3f2f75a5a1a4",
                "timestamp": "2026-01-01T00:00:00Z",
                "data": {"channel": "alerts"},
            }
        )
        removed = websocket.receive_json()
        assert removed["type"] == "subscription.removed"
