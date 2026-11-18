"""SIM-01 to SIM-03. Local fictitious generator; it never reaches real equipment."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from ..deps import get_db
from ..errors import APIError
from ..models import SimulationState, User
from ..schemas import SimulationEnvelope, SimulationOut, SimulationStart
from ..security import get_current_user, require_roles
from ..services.outbox import enqueue

router = APIRouter(prefix="/simulation", tags=["simulation"])

require_operator = require_roles("admin", "operator")

STATE_AGGREGATE_ID = uuid.uuid5(uuid.NAMESPACE_URL, "cyber-hydrovolt:simulation-state")


def _state(db: Session, request: Request) -> SimulationState:
    state = db.get(SimulationState, 1)
    if state is None:
        state = SimulationState(
            id=1,
            enabled=False,
            status="stopped",
            interval_ms=request.app.state.settings.simulation_default_interval_ms,
        )
        db.add(state)
        db.commit()
        db.refresh(state)
    return state


def _payload(state: SimulationState) -> SimulationOut:
    return SimulationOut.model_validate(state)


def _publish(db: Session, state: SimulationState) -> None:
    enqueue(
        db,
        "simulation.status",
        STATE_AGGREGATE_ID,
        {"simulation": _payload(state).model_dump(mode="json")},
    )
    db.commit()


@router.get("", response_model=SimulationEnvelope, operation_id="SIM-01")
def get_simulation(
    request: Request,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> SimulationEnvelope:
    return SimulationEnvelope(data=_payload(_state(db, request)))


@router.post(
    "/start",
    response_model=SimulationEnvelope,
    status_code=status.HTTP_202_ACCEPTED,
    operation_id="SIM-02",
)
async def start_simulation(
    request: Request,
    payload: SimulationStart | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_operator),
) -> SimulationEnvelope:
    runner = request.app.state.simulation_runner
    state = _state(db, request)
    if state.enabled or runner.running:
        raise APIError(
            409, "SIMULATION_ALREADY_RUNNING", "Ya existe una simulación activa."
        )
    options = payload or SimulationStart()
    state.enabled = True
    state.status = "running"
    state.scenario_id = options.scenario_id
    state.interval_ms = options.interval_ms
    db.commit()
    db.refresh(state)
    _publish(db, state)
    db.refresh(state)
    runner.start(request.app, options.interval_ms, options.scenario_id)
    return SimulationEnvelope(data=_payload(state))


@router.post("/stop", response_model=SimulationEnvelope, operation_id="SIM-03")
async def stop_simulation(
    request: Request,
    db: Session = Depends(get_db),
    _: User = Depends(require_operator),
) -> SimulationEnvelope:
    state = _state(db, request)
    await request.app.state.simulation_runner.stop()
    state.enabled = False
    state.status = "stopped"
    state.scenario_id = None
    db.commit()
    db.refresh(state)
    _publish(db, state)
    db.refresh(state)
    return SimulationEnvelope(data=_payload(state))
