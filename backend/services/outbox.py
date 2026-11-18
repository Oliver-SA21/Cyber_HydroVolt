"""Transactional outbox and post-commit WebSocket publication."""

from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import OutboxMessage

logger = logging.getLogger(__name__)


def enqueue(
    db: Session,
    event_type: str,
    aggregate_id: uuid.UUID,
    payload: dict[str, Any],
) -> OutboxMessage:
    message = OutboxMessage(
        event_type=event_type,
        aggregate_id=aggregate_id,
        payload=payload,
    )
    db.add(message)
    return message


async def dispatch_once(app) -> int:
    """Publish a batch of committed outbox rows. Returns the dispatched count."""
    factory = app.state.session_factory
    manager = getattr(app.state, "ws_manager", None)
    db: Session = factory()
    dispatched = 0
    try:
        rows = list(
            db.scalars(
                select(OutboxMessage)
                .where(OutboxMessage.published_at.is_(None))
                .order_by(OutboxMessage.created_at)
                .limit(100)
            )
        )
        for row in rows:
            if manager is not None:
                await manager.broadcast(row.event_type, row.payload)
            row.published_at = datetime.now(timezone.utc)
            row.attempts += 1
            dispatched += 1
        db.commit()
    except Exception:  # pragma: no cover - defensive logging only
        db.rollback()
        logger.exception("Outbox dispatch failed")
    finally:
        db.close()
    return dispatched


async def publisher_loop(app) -> None:
    interval = app.state.settings.outbox_poll_seconds
    while True:
        await dispatch_once(app)
        await asyncio.sleep(interval)
