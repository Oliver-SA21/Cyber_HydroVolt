"""REP-01 to REP-04. JSON and CSV reports; PDF is out of scope until approved."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..deps import get_db
from ..errors import APIError
from ..models import Report, User
from ..routers.common import Pagination, pagination
from ..schemas import (
    ReportCreate,
    ReportEnvelope,
    ReportList,
    ReportOut,
    ReportStatus,
)
from ..security import get_current_user, require_roles
from ..services.reports import generate_report

router = APIRouter(prefix="/reports", tags=["reports"])

require_creator = require_roles("admin", "operator", "analyst")


def _run_report(app, report_id: uuid.UUID) -> None:
    db: Session = app.state.session_factory()
    try:
        report = db.get(Report, report_id)
        if report is not None:
            generate_report(db, report)
    finally:
        db.close()


@router.post(
    "",
    response_model=ReportEnvelope,
    status_code=status.HTTP_202_ACCEPTED,
    operation_id="REP-01",
)
def create_report(
    payload: ReportCreate,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    actor: User = Depends(require_creator),
) -> ReportEnvelope:
    parameters = {
        "from": payload.from_.isoformat().replace("+00:00", "Z"),
        "to": payload.to.isoformat().replace("+00:00", "Z"),
        "filters": payload.filters or {},
    }
    if payload.filters is not None:
        import json

        encoded = json.dumps(payload.filters, ensure_ascii=False).encode("utf-8")
        if len(encoded) > 8 * 1024:
            raise APIError(
                422,
                "VALIDATION_ERROR",
                "La solicitud no es válida.",
                [{"field": "filters", "issue": "Los filtros superan 8 KB."}],
            )
    report = Report(
        report_type=payload.report_type,
        status="queued",
        parameters=parameters,
        format=payload.format,
        created_by=actor.id,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    background_tasks.add_task(_run_report, request.app, report.id)
    return ReportEnvelope(data=ReportOut.model_validate(report))


@router.get("", response_model=ReportList, operation_id="REP-02")
def list_reports(
    status_: ReportStatus | None = Query(default=None, alias="status"),
    page: Pagination = Depends(pagination),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ReportList:
    statement = select(Report)
    count_statement = select(func.count()).select_from(Report)
    filters = []
    if "admin" not in (user.roles or []):
        filters.append(Report.created_by == user.id)
    if status_ is not None:
        filters.append(Report.status == status_)
    if filters:
        statement = statement.where(*filters)
        count_statement = count_statement.where(*filters)
    total = db.scalar(count_statement) or 0
    rows = db.scalars(
        statement.order_by(Report.created_at.desc(), Report.id.desc())
        .limit(page.limit)
        .offset(page.offset)
    )
    return ReportList(
        data=[ReportOut.model_validate(row) for row in rows], page=page.page(total)
    )


def _get_visible_report(db: Session, report_id: uuid.UUID, user: User) -> Report:
    report = db.get(Report, report_id)
    if report is None or (
        "admin" not in (user.roles or []) and report.created_by != user.id
    ):
        raise APIError(404, "NOT_FOUND", "Reporte no encontrado.")
    return report


@router.get("/{report_id}", response_model=ReportEnvelope, operation_id="REP-03")
def get_report(
    report_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ReportEnvelope:
    report = _get_visible_report(db, report_id, user)
    return ReportEnvelope(data=ReportOut.model_validate(report))


@router.get("/{report_id}/content", operation_id="REP-04")
def get_report_content(
    report_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Response:
    report = _get_visible_report(db, report_id, user)
    if report.status != "completed":
        raise APIError(
            409,
            "REPORT_NOT_READY",
            "El reporte todavía no está disponible.",
            [{"field": "status", "issue": report.status}],
        )
    if report.format == "csv":
        csv_text = (report.result or {}).get("csv", "")
        return Response(
            content=csv_text,
            media_type="text/csv",
            headers={
                "Content-Disposition": f'attachment; filename="report-{report.id}.csv"'
            },
        )
    return Response(
        content=__import__("json").dumps(
            {"data": report.result or {}}, ensure_ascii=False
        ),
        media_type="application/json",
    )
