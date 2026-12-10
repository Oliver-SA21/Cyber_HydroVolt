"""Access audit trail (RF-13, RNF-05).

Login, failed login and logout are recorded as rows of the existing ``events``
table, so they are consultable through EVT-02 and published through the same
outbox as any other event. Nothing secret is ever stored: no password, no
token, no token identifier. The failed-login record keeps only the submitted
username (truncated) because it is the datum a security reviewer needs.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ..models import Event
from ..schemas import EventOut
from .outbox import enqueue

logger = logging.getLogger(__name__)

AUTH_SOURCE = "auth"
LOGIN_SUCCEEDED = "auth.login.succeeded"
LOGIN_FAILED = "auth.login.failed"
LOGOUT = "auth.logout"
MAX_LOGGED_USERNAME = 80


def add_access_event(
    db: Session,
    *,
    event_type: str,
    severity: str,
    description: str,
    user_id: uuid.UUID | None = None,
    metadata: dict[str, Any] | None = None,
) -> Event:
    """Stage an access event (and its outbox message) in the caller's transaction.

    The caller commits, so the audit row is atomic with the change it audits
    (for example, the revocation record of a logout).
    """
    event = Event(
        event_type=event_type,
        occurred_at=datetime.now(timezone.utc),
        severity=severity,
        description=description,
        source=AUTH_SOURCE,
        event_metadata=metadata,
        created_by=user_id,
    )
    db.add(event)
    db.flush()
    enqueue(
        db,
        "event.created",
        event.id,
        {"event": EventOut.model_validate(event).model_dump(mode="json")},
    )
    return event


def record_failed_login(db: Session, username: str) -> None:
    """Best effort: an audit failure must never change the 401 the client gets."""
    try:
        add_access_event(
            db,
            event_type=LOGIN_FAILED,
            severity="medium",
            description="Intento de inicio de sesión fallido.",
            metadata={"username": username[:MAX_LOGGED_USERNAME]},
        )
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        logger.exception("No se pudo registrar el intento de acceso fallido.")
