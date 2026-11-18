"""Alert status transitions and immutable observations (RF-26/RF-27)."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..errors import APIError
from ..models import Alert, AlertObservation, AlertStatusChange, User
from ..schemas import (
    AlertObservationCreate,
    AlertObservationOut,
    AlertOut,
    AlertPatch,
    AlertStatusChangeOut,
)
from .outbox import enqueue

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "pending": {"under_investigation"},
    "under_investigation": {"attended"},
    "attended": {"under_investigation"},
}


def get_alert_or_404(db: Session, alert_id: uuid.UUID) -> Alert:
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise APIError(404, "NOT_FOUND", "Alerta no encontrada.")
    return alert


def change_status(
    db: Session,
    alert: Alert,
    patch: AlertPatch,
    actor: User,
) -> AlertStatusChange:
    previous = alert.status
    target = patch.status
    if target not in ALLOWED_TRANSITIONS.get(previous, set()):
        raise APIError(
            409,
            "INVALID_TRANSITION",
            f"Transición no permitida: {previous} -> {target}.",
        )
    alert.status = target
    if patch.resolution_note is not None:
        alert.resolution_note = patch.resolution_note
    change = AlertStatusChange(
        alert_id=alert.id,
        previous_status=previous,
        new_status=target,
        changed_by=actor.id,
    )
    db.add(change)
    db.flush()
    enqueue(
        db,
        "alert.updated",
        alert.id,
        {"alert": AlertOut.model_validate(alert).model_dump(mode="json")},
    )
    db.commit()
    db.refresh(change)
    return change


def add_observation(
    db: Session,
    alert: Alert,
    payload: AlertObservationCreate,
    actor: User,
) -> AlertObservation:
    observation = AlertObservation(
        alert_id=alert.id,
        content=payload.content,
        author_id=actor.id,
    )
    db.add(observation)
    db.commit()
    db.refresh(observation)
    # RF-27: observations intentionally do not create WebSocket events.
    return observation


def observation_payload(observation: AlertObservation) -> dict:
    return {
        "data": AlertObservationOut.model_validate(observation).model_dump(mode="json")
    }


def status_change_payload(change: AlertStatusChange) -> dict:
    return {
        "data": AlertStatusChangeOut.model_validate(change).model_dump(mode="json")
    }


def list_status_changes(db: Session, alert_id: uuid.UUID, limit: int, offset: int):
    return list(
        db.scalars(
            select(AlertStatusChange)
            .where(AlertStatusChange.alert_id == alert_id)
            .order_by(AlertStatusChange.changed_at.asc())
            .limit(limit)
            .offset(offset)
        )
    )


def list_observations(db: Session, alert_id: uuid.UUID, limit: int, offset: int):
    return list(
        db.scalars(
            select(AlertObservation)
            .where(AlertObservation.alert_id == alert_id)
            .order_by(AlertObservation.created_at.asc())
            .limit(limit)
            .offset(offset)
        )
    )
