"""Backend compatibility with the final schema, on a REAL PostgreSQL server.

Runs the existing services (``analysis``, ``alerts``, ``outbox``) through the ORM
against a database built by ``alembic upgrade head`` to prove that the corrected
schema does not break them. Skipped unless ``CHV_TEST_POSTGRES_ADMIN_URL`` is set
(see ``test_postgres_schema.py``).

The alert-transition test also needs ``backend.errors``; it is skipped when that
module is not importable.
"""

from __future__ import annotations

import os
import subprocess
import sys
import uuid
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import pytest

psycopg = pytest.importorskip("psycopg")
sqlalchemy = pytest.importorskip("sqlalchemy")
from sqlalchemy import create_engine, select  # noqa: E402
from sqlalchemy.exc import IntegrityError  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

ADMIN_URL = os.environ.get("CHV_TEST_POSTGRES_ADMIN_URL", "")
pytestmark = pytest.mark.skipif(
    not ADMIN_URL, reason="CHV_TEST_POSTGRES_ADMIN_URL no está definida"
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def _dsn(database: str) -> str:
    return urlunsplit(urlsplit(ADMIN_URL)._replace(path=f"/{database}"))


@pytest.fixture(scope="module")
def engine():
    name = f"chv_test_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(ADMIN_URL, autocommit=True) as conn:
        conn.execute(f'CREATE DATABASE "{name}"')
    url = _dsn(name).replace("postgresql://", "postgresql+psycopg://", 1)
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "-c", str(REPO_ROOT / "alembic.ini"), "upgrade", "head"],
        cwd=REPO_ROOT,
        env={**os.environ, "CHV_DATABASE_URL": url},
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    eng = create_engine(url)
    yield eng
    eng.dispose()
    with psycopg.connect(ADMIN_URL, autocommit=True) as conn:
        conn.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')


@pytest.fixture()
def db(engine):
    with Session(engine, expire_on_commit=False) as session:
        yield session
        session.rollback()


class _CapturingMongo:
    enabled = True

    def __init__(self) -> None:
        self.documents: list[dict] = []

    def save_analysis_context_sync(self, document: dict) -> bool:
        self.documents.append(document)
        return True


def _catalog(db: Session):
    from backend.models import Device, Sensor, User

    user = User(
        username=f"u_{uuid.uuid4().hex[:8]}",
        password_hash="x",
        display_name="Operador de prueba",
        roles=["operator"],
    )
    device = Device(code=f"D_{uuid.uuid4().hex[:8]}", name="Turbina simulada")
    db.add_all([user, device])
    db.flush()
    sensor = Sensor(
        device_id=device.id,
        code="FLOW-1",
        name="Caudal",
        measurement_type="flow",
        unit="m3/s",
    )
    db.add(sensor)
    db.flush()
    return user, device, sensor


def _readings(db: Session, sensor, values):
    from datetime import datetime, timedelta, timezone

    from backend.models import Measurement

    start = datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)
    rows = []
    for index, value in enumerate(values):
        row = Measurement(
            sensor_id=sensor.id,
            observed_at=start + timedelta(seconds=index),
            value=value,
            unit="m3/s",
            source_id=f"flow:{uuid.uuid4().hex[:6]}:{index}",
        )
        db.add(row)
        rows.append(row)
    db.flush()
    return rows


def test_orm_defaults_work_without_server_side_defaults(db):
    _, _, sensor = _catalog(db)
    (row,) = _readings(db, sensor, [41.0])
    assert row.quality == "valid" and row.received_at is not None


def test_analysis_creates_one_anomaly_one_alert_and_outbox_rows(db):
    from backend.config import Settings
    from backend.models import Alert, Anomaly, OutboxMessage
    from backend.services.analysis import analyze_measurement

    _, device, sensor = _catalog(db)
    rows = _readings(db, sensor, [45.0, 45.4, 44.8, 45.1, 45.3, 44.9, 45.2, 90.0])
    settings = Settings(database_url="postgresql+psycopg://localhost/ignored")
    mongo = _CapturingMongo()

    anomaly, alert = analyze_measurement(db, rows[-1], settings, mongo_store=mongo)

    assert anomaly is not None and alert is not None
    assert anomaly.measurement_id == rows[-1].id
    assert alert.status == "pending" and alert.severity in {"low", "medium", "high", "critical"}
    assert alert.source_anomaly_id == anomaly.id
    kinds = {
        row.event_type
        for row in db.scalars(
            select(OutboxMessage).where(OutboxMessage.aggregate_id.in_([anomaly.id, alert.id]))
        )
    }
    assert kinds == {"anomaly.created", "alert.created"}
    assert len(mongo.documents) == 1
    assert mongo.documents[0]["anomaly_id"] == str(anomaly.id)
    assert mongo.documents[0]["device_id"] == str(device.id)

    # Re-analysing the same measurement is idempotent: no second alert.
    again, new_alert = analyze_measurement(db, rows[-1], settings, mongo_store=mongo)
    assert again.id == anomaly.id and new_alert is None
    assert db.query(Alert).filter(Alert.source_anomaly_id == anomaly.id).count() == 1
    assert db.query(Anomaly).filter(Anomaly.measurement_id == rows[-1].id).count() == 1


def test_a_later_model_version_can_store_its_own_result(db):
    """Approved AI decision: reprocessing never overwrites a previous result."""
    from backend.models import Anomaly

    _, _, sensor = _catalog(db)
    (row,) = _readings(db, sensor, [10.0])
    first = Anomaly(sensor_id=sensor.id, measurement_id=row.id, score=5.0, detector="robust_zscore", model_version="1")
    second = Anomaly(sensor_id=sensor.id, measurement_id=row.id, score=5.5, detector="robust_zscore", model_version="2")
    db.add_all([first, second])
    db.flush()
    assert first.id != second.id
    duplicate = Anomaly(sensor_id=sensor.id, measurement_id=row.id, score=1.0, detector="robust_zscore", model_version="2")
    db.add(duplicate)
    with pytest.raises(IntegrityError):
        db.flush()


def test_alert_transitions_and_observations_through_the_service(db):
    pytest.importorskip("backend.errors")
    from backend.models import Alert, AlertObservation, AlertStatusChange
    from backend.schemas import AlertObservationCreate, AlertPatch
    from backend.services.alerts import add_observation, change_status

    user, _, _ = _catalog(db)
    alert = Alert(severity="high", status="pending", title="t", description="d")
    db.add(alert)
    db.commit()

    change_status(db, alert, AlertPatch(status="under_investigation"), user)
    change_status(db, alert, AlertPatch(status="attended", resolution_note="Revisada"), user)
    change_status(db, alert, AlertPatch(status="under_investigation"), user)  # allowed by RF-26 decision
    add_observation(db, alert, AlertObservationCreate(content="Sin hallazgos"), user)
    add_observation(db, alert, AlertObservationCreate(content="Corrección: sensor recalibrado"), user)

    history = list(
        db.scalars(
            select(AlertStatusChange)
            .where(AlertStatusChange.alert_id == alert.id)
            .order_by(AlertStatusChange.changed_at)
        )
    )
    assert [(h.previous_status, h.new_status) for h in history] == [
        ("pending", "under_investigation"),
        ("under_investigation", "attended"),
        ("attended", "under_investigation"),
    ]
    assert db.query(AlertObservation).filter_by(alert_id=alert.id).count() == 2


def test_orm_cannot_edit_or_delete_history_or_observations(db):
    from backend.models import Alert, AlertObservation

    user, _, _ = _catalog(db)
    alert = Alert(severity="low", status="pending", title="t", description="d")
    db.add(alert)
    db.flush()
    observation = AlertObservation(alert_id=alert.id, content="original", author_id=user.id)
    db.add(observation)
    db.flush()
    db.commit()

    observation.content = "editada"
    with pytest.raises(IntegrityError):
        db.flush()
    db.rollback()

    observation = db.get(AlertObservation, observation.id)
    db.delete(observation)
    with pytest.raises(IntegrityError):
        db.flush()


def test_orm_rejects_a_fourth_role(db):
    from backend.models import User

    db.add(User(username=f"x_{uuid.uuid4().hex[:8]}", password_hash="x", display_name="X", roles=["analyst"]))
    with pytest.raises(IntegrityError):
        db.flush()


def test_orm_rejects_a_user_without_roles(db):
    from backend.models import User

    db.add(User(username=f"x_{uuid.uuid4().hex[:8]}", password_hash="x", display_name="X", roles=[]))
    with pytest.raises(IntegrityError):
        db.flush()
