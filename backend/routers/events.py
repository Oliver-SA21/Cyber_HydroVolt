"""EVT-01 to EVT-03. Simulated or manually registered events, never control commands."""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..deps import get_db
from ..errors import APIError
from ..models import Device, Event, User
from ..routers.common import Pagination, pagination, validate_range
from ..schemas import (
    EventCreate,
    EventEnvelope,
    EventList,
    EventOut,
    Severity,
)
from ..security import get_current_user, require_roles
from ..services.outbox import enqueue

router = APIRouter(prefix="/events", tags=["events"])

MAX_METADATA_BYTES = 16 * 1024


@router.post(
    "",
    response_model=EventEnvelope,
    status_code=status.HTTP_201_CREATED,
    operation_id="EVT-01",
)
def create_event(
    payload: EventCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles("admin", "operator")),
) -> EventEnvelope:
    if payload.device_id is not None and db.get(Device, payload.device_id) is None:
        raise APIError(
            422,
            "VALIDATION_ERROR",
            "La solicitud no es válida.",
            [{"field": "device_id", "issue": "Dispositivo inexistente."}],
        )
    if payload.metadata is not None:
        encoded: Any = json.dumps(payload.metadata, ensure_ascii=False)
        if len(encoded.encode("utf-8")) > MAX_METADATA_BYTES:
            raise APIError(
                422,
                "VALIDATION_ERROR",
                "La solicitud no es válida.",
                [{"field": "metadata", "issue": "Los metadatos superan 16 KB."}],
            )
    event = Event(
        event_type=payload.event_type,
        occurred_at=payload.occurred_at,
        severity=payload.severity,
        description=payload.description,
        source=payload.source,
        device_id=payload.device_id,
        event_metadata=payload.metadata,
        created_by=actor.id,
    )
    db.add(event)
    db.flush()
    enqueue(
        db,
        "event.created",
        event.id,
        {"event": EventOut.model_validate(event).model_dump(mode="json")},
    )
    db.commit()
    db.refresh(event)
    return EventEnvelope(data=EventOut.model_validate(event))


@router.get("", response_model=EventList, operation_id="EVT-02")
def list_events(
    from_: datetime | None = Query(default=None, alias="from"),
    to: datetime | None = Query(default=None),
    device_id: uuid.UUID | None = Query(default=None),
    event_type: str | None = Query(default=None, max_length=80),
    severity: Severity | None = Query(default=None),
    page: Pagination = Depends(pagination),
    db: Session = Depends(get_db),
    # EVT-02 is read-only: any active authenticated role can consult the event
    # history (RF-16). Write operations still require admin/operator.
    _: User = Depends(get_current_user),
) -> EventList:
    validate_range(from_, to)
    statement = select(Event)
    count_statement = select(func.count()).select_from(Event)
    filters = []
    if from_ is not None:
        filters.append(Event.occurred_at >= from_)
    if to is not None:
        filters.append(Event.occurred_at <= to)
    if device_id is not None:
        filters.append(Event.device_id == device_id)
    if event_type is not None:
        filters.append(Event.event_type == event_type)
    if severity is not None:
        filters.append(Event.severity == severity)
    if filters:
        statement = statement.where(*filters)
        count_statement = count_statement.where(*filters)
    total = db.scalar(count_statement) or 0
    rows = db.scalars(
        statement.order_by(Event.occurred_at.desc(), Event.id.desc())
        .limit(page.limit)
        .offset(page.offset)
    )
    return EventList(
        data=[EventOut.model_validate(row) for row in rows], page=page.page(total)
    )


@router.get("/{event_id}", response_model=EventEnvelope, operation_id="EVT-03")
def get_event(
    event_id: uuid.UUID,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> EventEnvelope:
    event = db.get(Event, event_id)
    if event is None:
        raise APIError(404, "NOT_FOUND", "Evento no encontrado.")
    return EventEnvelope(data=EventOut.model_validate(event))
