"""Transactional outbox and post-commit WebSocket publication.

The outbox is persisted in PostgreSQL in the same transaction as the domain
change. A single in-process publisher reads committed rows, retries with
progressive backoff and marks a row as published only after the send attempt.
Rows are never deleted to free resources, so a restart can resume pending work.
The WebSocket envelope uses the outbox row id as ``event_id``; that makes
deduplication stable across retries.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..models import OutboxMessage

logger = logging.getLogger(__name__)


def enqueue(
    db: Session,
    event_type: str,
    aggregate_id: uuid.UUID,
    payload: dict[str, Any],
) -> OutboxMessage:
    now = datetime.now(timezone.utc)
    message = OutboxMessage(
        event_type=event_type,
        aggregate_id=aggregate_id,
        payload=payload,
        available_at=now,
    )
    db.add(message)
    return message


def _backoff_seconds(attempts: int, maximum: float) -> float:
    # 1, 2, 4, 8 ... seconds, capped. No row is discarded.
    return min(float(2 ** max(attempts, 1)), maximum)


async def dispatch_once(app) -> int:
    """Publish a batch of committed outbox rows. Returns the dispatched count."""
    factory = app.state.session_factory
    manager = getattr(app.state, "ws_manager", None)
    settings = app.state.settings
    db: Session = factory()
    dispatched = 0
    now = datetime.now(timezone.utc)
    try:
        statement = (
            select(OutboxMessage)
            .where(
                OutboxMessage.published_at.is_(None),
                or_(
                    OutboxMessage.available_at.is_(None),
                    OutboxMessage.available_at <= now,
                ),
            )
            .order_by(OutboxMessage.created_at)
            .limit(settings.outbox_batch_size)
        )
        if db.get_bind().dialect.name == "postgresql":
            statement = statement.with_for_update(skip_locked=True)
        rows = list(db.scalars(statement))
        for row in rows:
            try:
                if manager is not None:
                    await manager.broadcast(
                        row.event_type, row.payload, event_id=str(row.id)
                    )
            except Exception as exc:  # network/client failure: retry later
                row.attempts += 1
                row.last_error = f"{type(exc).__name__}: {exc}"[:1000]
                row.available_at = now + timedelta(
                    seconds=_backoff_seconds(row.attempts, settings.outbox_max_backoff_seconds)
                )
                logger.warning(
                    "Outbox %s failed (attempt %s); retry scheduled",
                    row.id,
                    row.attempts,
                )
                continue
            row.published_at = datetime.now(timezone.utc)
            row.attempts += 1
            row.last_error = None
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
        try:
            await dispatch_once(app)
        except Exception:  # pragma: no cover - keep the loop alive
            logger.exception("Unexpected outbox publisher failure")
        await asyncio.sleep(interval)
