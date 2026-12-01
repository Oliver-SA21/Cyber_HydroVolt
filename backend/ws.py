"""WebSocket notifications and subscriptions.

The socket only transports persisted notifications and client subscription
commands; it never accepts domain mutations. Correlation and payload typing
remain the pending decisions H5/H6 documented in ``websocket.md``.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from fastapi import WebSocket, WebSocketDisconnect
from sqlalchemy import select

from .models import Alert, Device, Event, RevokedToken, Sensor, User
from .security import authenticate_websocket

logger = logging.getLogger(__name__)

SUBPROTOCOL = "cyber-hydrovolt.v1"
CHANNELS = {"telemetry", "anomalies", "alerts", "events", "simulation"}
SEND_TIMEOUT_SECONDS = 5.0
EVENT_CHANNEL = {
    "telemetry.measurement": "telemetry",
    "anomaly.created": "anomalies",
    "alert.created": "alerts",
    "alert.updated": "alerts",
    "event.created": "events",
    "simulation.status": "simulation",
}


def envelope(
    event_type: str, data: dict[str, Any], event_id: str | None = None
) -> dict[str, Any]:
    return {
        "type": event_type,
        "event_id": event_id or str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "data": data,
    }


def error_envelope(
    code: str, message: str, retryable: bool, event_id: str | None = None
):
    payload: dict[str, Any] = {
        "type": "error",
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "data": {"code": code, "message": message, "retryable": retryable},
    }
    if event_id:
        payload["event_id"] = event_id
    return payload


@dataclass
class Subscription:
    """Resolved subscription target.

    ``ids`` holds sensor ids for telemetry/anomalies and resource ids for
    alerts/events. ``None`` means every resource of the channel; an empty set
    matches nothing (for example, a device without sensors).
    """

    ids: set[uuid.UUID] | None = None


@dataclass
class ConnectionState:
    websocket: WebSocket
    user_id: uuid.UUID
    roles: list[str]
    token_jti: str
    token_expires_at: datetime | None = None
    subscriptions: dict[str, Subscription] = field(default_factory=dict)


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: list[ConnectionState] = []

    async def connect(
        self,
        websocket: WebSocket,
        user,
        subprotocol: str | None,
        token_expires_at: datetime | None,
        token_jti: str,
    ) -> ConnectionState:
        await websocket.accept(subprotocol=subprotocol)
        state = ConnectionState(
            websocket=websocket,
            user_id=user.id,
            roles=list(user.roles or []),
            token_expires_at=token_expires_at,
            token_jti=token_jti,
        )
        self._connections.append(state)
        return state

    def disconnect(self, state: ConnectionState) -> None:
        if state in self._connections:
            self._connections.remove(state)

    async def broadcast(
        self, event_type: str, payload: dict[str, Any], event_id: str | None = None
    ) -> None:
        channel = EVENT_CHANNEL.get(event_type)
        if channel is None:
            return
        message = envelope(event_type, payload, event_id=event_id)
        for state in list(self._connections):
            subscription = state.subscriptions.get(channel)
            if subscription is None:
                continue
            if subscription.ids is not None and not self._matches(
                channel, subscription, payload
            ):
                continue
            try:
                await asyncio.wait_for(
                    state.websocket.send_json(message),
                    timeout=SEND_TIMEOUT_SECONDS,
                )
            except Exception:
                self.disconnect(state)

    @staticmethod
    def _matches(
        channel: str, subscription: Subscription, payload: dict[str, Any]
    ) -> bool:
        ids = {str(item) for item in subscription.ids}
        if channel == "telemetry":
            return str(payload.get("measurement", {}).get("sensor_id")) in ids
        if channel == "anomalies":
            return str(payload.get("anomaly", {}).get("sensor_id")) in ids
        if channel == "alerts":
            return str(payload.get("alert", {}).get("id")) in ids
        if channel == "events":
            event = payload.get("event", {})
            return str(event.get("id")) in ids or str(event.get("device_id")) in ids
        return True


def _valid_uuid(value: Any) -> bool:
    try:
        uuid.UUID(str(value))
        return True
    except (TypeError, ValueError):
        return False


def _sensor_ids_for_device(db, device_id: uuid.UUID) -> set[uuid.UUID]:
    return set(db.scalars(select(Sensor.id).where(Sensor.device_id == device_id)))


def _resolve_subscription(
    channel: str,
    resource_id: uuid.UUID,
    db,
) -> Subscription | None:
    """Resolve a sensor, device, alert or event target; None if it does not exist."""
    if channel in {"telemetry", "anomalies"}:
        if db.scalar(select(Sensor.id).where(Sensor.id == resource_id)) is not None:
            return Subscription(ids={resource_id})
        if db.scalar(select(Device.id).where(Device.id == resource_id)) is not None:
            return Subscription(ids=_sensor_ids_for_device(db, resource_id))
        return None
    if channel == "alerts":
        if db.scalar(select(Alert.id).where(Alert.id == resource_id)) is not None:
            return Subscription(ids={resource_id})
        return None
    if channel == "events":
        if db.scalar(select(Event.id).where(Event.id == resource_id)) is not None:
            return Subscription(ids={resource_id})
        if db.scalar(select(Device.id).where(Device.id == resource_id)) is not None:
            return Subscription(ids={resource_id})
        return None
    return Subscription()


async def websocket_endpoint(websocket: WebSocket) -> None:
    app = websocket.app
    factory = app.state.session_factory
    db = factory()
    state = None
    try:
        authenticated = authenticate_websocket(websocket, db)
        if authenticated is None:
            # Accept first so the documented application close code can be sent.
            await websocket.accept()
            await websocket.close(code=4401)
            return
        user, token_expires_at, token_jti = authenticated
        offered = websocket.scope.get("subprotocols") or []
        subprotocol = (
            SUBPROTOCOL if SUBPROTOCOL in offered else (offered[0] if offered else None)
        )
        manager: ConnectionManager = app.state.ws_manager
        state = await manager.connect(
            websocket,
            user,
            subprotocol,
            token_expires_at=token_expires_at,
            token_jti=token_jti,
        )
        while True:
            message = await websocket.receive_json()
            # The token can expire and the user can be deactivated while the
            # socket is open; revalidate before accepting another command.
            if (
                state.token_expires_at is not None
                and datetime.now(timezone.utc) >= state.token_expires_at
            ):
                await websocket.close(code=4401)
                return

            db.expire_all()

            revoked = db.scalar(
                select(RevokedToken).where(RevokedToken.jti == state.token_jti)
            )
            if revoked is not None:
                await websocket.close(code=4401)
                return

            fresh = db.get(User, state.user_id)

            if fresh is None or not fresh.is_active:
                await websocket.close(code=4401)
                return
            if not isinstance(message, dict):
                await websocket.send_json(
                    error_envelope("VALIDATION_ERROR", "Mensaje inválido.", False)
                )
                continue
            msg_type = message.get("type")
            request_event_id = str(message.get("event_id") or "") or None
            if request_event_id and not _valid_uuid(request_event_id):
                request_event_id = None
            data = message.get("data") if isinstance(message.get("data"), dict) else {}

            if msg_type == "ping":
                await websocket.send_json(envelope("pong", {}))
                continue

            if msg_type in {"subscribe", "unsubscribe"}:
                if request_event_id is None:
                    await websocket.send_json(
                        error_envelope(
                            "VALIDATION_ERROR",
                            "event_id UUID requerido.",
                            False,
                        )
                    )
                    continue
                channel = data.get("channel")
                if channel not in CHANNELS:
                    await websocket.send_json(
                        error_envelope(
                            "VALIDATION_ERROR",
                            "Canal no permitido.",
                            False,
                            request_event_id,
                        )
                    )
                    continue
                if channel == "simulation" and not {"admin", "operator"}.intersection(
                    set(fresh.roles or [])
                ):
                    await websocket.send_json(
                        error_envelope(
                            "FORBIDDEN", "Canal no autorizado.", False, request_event_id
                        )
                    )
                    continue
                resource_raw = data.get("resource_id")
                subscription = Subscription()
                if resource_raw is not None:
                    if not _valid_uuid(resource_raw):
                        await websocket.send_json(
                            error_envelope(
                                "VALIDATION_ERROR",
                                "resource_id inválido.",
                                False,
                                request_event_id,
                            )
                        )
                        continue
                    resource_id = uuid.UUID(str(resource_raw))
                    resolved = _resolve_subscription(channel, resource_id, db)
                    if resolved is None:
                        await websocket.send_json(
                            error_envelope(
                                "NOT_FOUND",
                                "Recurso inexistente.",
                                False,
                                request_event_id,
                            )
                        )
                        continue
                    subscription = resolved
                elif channel == "telemetry":
                    # WS-01: telemetry must be scoped to an authorized resource.
                    await websocket.send_json(
                        error_envelope(
                            "VALIDATION_ERROR",
                            "resource_id requerido para telemetry.",
                            False,
                            request_event_id,
                        )
                    )
                    continue

                if msg_type == "subscribe":
                    state.subscriptions[channel] = subscription
                    ack_type = "subscription.ack"
                else:
                    state.subscriptions.pop(channel, None)
                    ack_type = "subscription.removed"
                await websocket.send_json(
                    envelope(
                        ack_type,
                        {
                            "channel": channel,
                            "resource_id": str(resource_raw) if resource_raw else None,
                        },
                    )
                )
                continue

            await websocket.send_json(
                error_envelope(
                    "VALIDATION_ERROR",
                    "Tipo de mensaje no soportado.",
                    False,
                    request_event_id,
                )
            )
    except WebSocketDisconnect:
        pass
    except Exception:
        logger.exception("WebSocket failure")
        try:
            await websocket.close(code=1011)
        except Exception:
            pass
    finally:
        if state is not None:
            app.state.ws_manager.disconnect(state)
        db.close()
