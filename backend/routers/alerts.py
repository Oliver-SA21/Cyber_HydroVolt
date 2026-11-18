"""ALT-01 to ALT-06. Alert follow-up, observations and status history."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..deps import get_db
from ..models import Alert, AlertObservation, AlertStatusChange, User
from ..routers.common import Pagination, pagination
from ..schemas import (
    AlertEnvelope,
    AlertList,
    AlertObservationCreate,
    AlertObservationEnvelope,
    AlertObservationList,
    AlertObservationOut,
    AlertOut,
    AlertPatch,
    AlertRisk,
    AlertStatus,
    AlertStatusChangeList,
    AlertStatusChangeOut,
)
from ..security import get_current_user, require_roles
from ..services.alerts import (
    add_observation,
    change_status,
    get_alert_or_404,
    list_observations,
    list_status_changes,
)

router = APIRouter(prefix="/alerts", tags=["alerts"])

require_follow_up = require_roles("admin", "operator", "analyst")


@router.get("", response_model=AlertList, operation_id="ALT-01")
def list_alerts(
    status_: AlertStatus | None = Query(default=None, alias="status"),
    severity: AlertRisk | None = None,
    page: Pagination = Depends(pagination),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> AlertList:
    statement = select(Alert)
    count_statement = select(func.count()).select_from(Alert)
    filters = []
    if status_ is not None:
        filters.append(Alert.status == status_)
    if severity is not None:
        filters.append(Alert.severity == severity)
    if filters:
        statement = statement.where(*filters)
        count_statement = count_statement.where(*filters)
    total = db.scalar(count_statement) or 0
    rows = db.scalars(
        statement.order_by(Alert.created_at.desc(), Alert.id.desc())
        .limit(page.limit)
        .offset(page.offset)
    )
    return AlertList(
        data=[AlertOut.model_validate(row) for row in rows], page=page.page(total)
    )


@router.get("/{alert_id}", response_model=AlertEnvelope, operation_id="ALT-02")
def get_alert(
    alert_id: uuid.UUID,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> AlertEnvelope:
    return AlertEnvelope(data=AlertOut.model_validate(get_alert_or_404(db, alert_id)))


@router.patch("/{alert_id}", response_model=AlertEnvelope, operation_id="ALT-03")
def patch_alert(
    alert_id: uuid.UUID,
    payload: AlertPatch,
    db: Session = Depends(get_db),
    actor: User = Depends(require_follow_up),
) -> AlertEnvelope:
    alert = get_alert_or_404(db, alert_id)
    change = change_status(db, alert, payload, actor)
    del change
    db.refresh(alert)
    return AlertEnvelope(data=AlertOut.model_validate(alert))


@router.get(
    "/{alert_id}/observations",
    response_model=AlertObservationList,
    operation_id="ALT-04",
)
def get_observations(
    alert_id: uuid.UUID,
    page: Pagination = Depends(pagination),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> AlertObservationList:
    get_alert_or_404(db, alert_id)
    total = (
        db.scalar(
            select(func.count())
            .select_from(AlertObservation)
            .where(AlertObservation.alert_id == alert_id)
        )
        or 0
    )
    rows = list_observations(db, alert_id, page.limit, page.offset)
    return AlertObservationList(
        data=[AlertObservationOut.model_validate(row) for row in rows],
        page=page.page(total),
    )


@router.post(
    "/{alert_id}/observations",
    response_model=AlertObservationEnvelope,
    status_code=status.HTTP_201_CREATED,
    operation_id="ALT-05",
)
def create_observation(
    alert_id: uuid.UUID,
    payload: AlertObservationCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_follow_up),
) -> AlertObservationEnvelope:
    alert = get_alert_or_404(db, alert_id)
    observation = add_observation(db, alert, payload, actor)
    return AlertObservationEnvelope(
        data=AlertObservationOut.model_validate(observation)
    )


@router.get(
    "/{alert_id}/status-history",
    response_model=AlertStatusChangeList,
    operation_id="ALT-06",
)
def get_status_history(
    alert_id: uuid.UUID,
    page: Pagination = Depends(pagination),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> AlertStatusChangeList:
    get_alert_or_404(db, alert_id)
    total = (
        db.scalar(
            select(func.count())
            .select_from(AlertStatusChange)
            .where(AlertStatusChange.alert_id == alert_id)
        )
        or 0
    )
    rows = list_status_changes(db, alert_id, page.limit, page.offset)
    return AlertStatusChangeList(
        data=[AlertStatusChangeOut.model_validate(row) for row in rows],
        page=page.page(total),
    )
