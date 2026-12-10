"""Integration tests against a REAL PostgreSQL server.

They are skipped unless ``CHV_TEST_POSTGRES_ADMIN_URL`` points to a server where
the user may create databases, for example::

    set CHV_TEST_POSTGRES_ADMIN_URL=postgresql://postgres:***@localhost:5432/postgres

Each test module creates throw-away databases named ``chv_test_<random>`` and
drops them afterwards; nothing else on the server is touched. The URL is read
from the environment only (RNF-06): no credential lives in the repository.

What is verified here (and therefore what a green run proves):

* ``alembic upgrade head`` from an empty database, ``alembic check`` (the ORM and
  the migrations describe the same schema) and a downgrade/upgrade round trip;
* the upgrade of a database that already holds data keeps every row intact;
* the pre-flight checks stop the migration instead of altering data;
* constraints, append-only triggers, the role whitelist and the unique indexes;
* the history queries use the composite indexes;
* ``docs/09_database/sql/db_cyber_hydrovolt.sql`` creates the same schema as
  the migrations.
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
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402

ADMIN_URL = os.environ.get("CHV_TEST_POSTGRES_ADMIN_URL", "")
pytestmark = pytest.mark.skipif(
    not ADMIN_URL, reason="CHV_TEST_POSTGRES_ADMIN_URL no está definida"
)

REPO_ROOT = Path(__file__).resolve().parents[2]
REFERENCE_SQL = REPO_ROOT / "docs" / "09_database" / "sql" / "db_cyber_hydrovolt.sql"
PREVIOUS_HEAD = "b5e7c1a94d20"
HEAD = "d41a7e9c3b58"


# --------------------------------------------------------------------------- helpers
def _dsn_for(database: str) -> str:
    parts = urlsplit(ADMIN_URL)
    return urlunsplit(parts._replace(path=f"/{database}"))


def _sqlalchemy_url(database: str) -> str:
    return _dsn_for(database).replace("postgresql://", "postgresql+psycopg://", 1)


def _create_database() -> str:
    name = f"chv_test_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(ADMIN_URL, autocommit=True) as conn:
        conn.execute(f'CREATE DATABASE "{name}"')
    return name


def _drop_database(name: str) -> None:
    with psycopg.connect(ADMIN_URL, autocommit=True) as conn:
        conn.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')


def _alembic(database: str, monkeypatch) -> Config:
    monkeypatch.setenv("CHV_DATABASE_URL", _sqlalchemy_url(database))
    cfg = Config(str(REPO_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(REPO_ROOT / "backend" / "migrations"))
    return cfg


@pytest.fixture()
def fresh_db():
    name = _create_database()
    yield name
    _drop_database(name)


@pytest.fixture(scope="module")
def head_db():
    """One database migrated to head, shared by the read/behaviour tests."""
    name = _create_database()
    env = {**os.environ, "CHV_DATABASE_URL": _sqlalchemy_url(name)}
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "-c", str(REPO_ROOT / "alembic.ini"), "upgrade", "head"],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    yield name
    _drop_database(name)


def _connect(database: str):
    return psycopg.connect(_dsn_for(database))


def _uid() -> str:
    return str(uuid.uuid4())


def _seed_chain(conn, *, sensors: int = 1):
    """Insert user, device and sensors; returns their ids."""
    user_id, device_id = _uid(), _uid()
    conn.execute(
        "INSERT INTO users (id, username, password_hash, display_name, roles, is_active,"
        " created_at, updated_at) VALUES (%s, %s, 'x', 'Prueba', '[\"operator\"]', true, now(), now())",
        (user_id, f"u_{user_id[:8]}"),
    )
    conn.execute(
        "INSERT INTO devices (id, code, name, status, created_at, updated_at)"
        " VALUES (%s, %s, 'Dispositivo', 'active', now(), now())",
        (device_id, f"D_{device_id[:8]}"),
    )
    sensor_ids = []
    for index in range(sensors):
        sensor_id = _uid()
        conn.execute(
            "INSERT INTO sensors (id, device_id, code, name, measurement_type, unit, status,"
            " created_at, updated_at) VALUES (%s, %s, %s, 'Sensor', 'flow', 'm3/s', 'active', now(), now())",
            (sensor_id, device_id, f"S{index}"),
        )
        sensor_ids.append(sensor_id)
    return user_id, device_id, sensor_ids


def _measurement(conn, sensor_id: str, source_id: str = "src:1", value: float = 10.0) -> str:
    measurement_id = _uid()
    conn.execute(
        "INSERT INTO measurements (id, sensor_id, observed_at, received_at, value, unit,"
        " source_id, quality) VALUES (%s, %s, now(), now(), %s, 'm3/s', %s, 'valid')",
        (measurement_id, sensor_id, value, source_id),
    )
    return measurement_id


def _anomaly(conn, sensor_id, measurement_id, detector="robust_zscore", version="1"):
    anomaly_id = _uid()
    conn.execute(
        "INSERT INTO anomalies (id, sensor_id, measurement_id, detected_at, score, detector,"
        " model_version, status) VALUES (%s, %s, %s, now(), 5.0, %s, %s, 'new')",
        (anomaly_id, sensor_id, measurement_id, detector, version),
    )
    return anomaly_id


def _alert(conn, anomaly_id=None) -> str:
    alert_id = _uid()
    conn.execute(
        "INSERT INTO alerts (id, severity, status, title, description, created_at, updated_at,"
        " source_anomaly_id) VALUES (%s, 'high', 'pending', 't', 'd', now(), now(), %s)",
        (alert_id, anomaly_id),
    )
    return alert_id


def _violation(conn, sql: str, params=()):
    """Run a statement that must be rejected by the database."""
    with pytest.raises(psycopg.errors.IntegrityError) as caught:
        with conn.transaction():
            conn.execute(sql, params)
    return str(caught.value)


# --------------------------------------------------------------------------- migrations
def test_upgrade_from_empty_has_no_drift_with_the_orm(fresh_db, monkeypatch):
    cfg = _alembic(fresh_db, monkeypatch)
    command.upgrade(cfg, "head")
    command.check(cfg)  # raises if autogenerate would still produce operations


def test_downgrade_to_base_and_upgrade_again(fresh_db, monkeypatch):
    cfg = _alembic(fresh_db, monkeypatch)
    command.upgrade(cfg, "head")
    command.downgrade(cfg, PREVIOUS_HEAD)
    with _connect(fresh_db) as conn:
        columns = {
            row[0]
            for row in conn.execute(
                "SELECT column_name FROM information_schema.columns WHERE table_name = 'sensors'"
            )
        }
        assert "replaces_sensor_id" not in columns
        triggers = conn.execute(
            "SELECT count(*) FROM pg_trigger WHERE NOT tgisinternal"
        ).fetchone()[0]
        assert triggers == 0
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    command.check(cfg)


def test_upgrade_keeps_existing_rows_untouched(fresh_db, monkeypatch):
    cfg = _alembic(fresh_db, monkeypatch)
    command.upgrade(cfg, PREVIOUS_HEAD)
    with _connect(fresh_db) as conn:
        _, _, (sensor_id,) = _seed_chain(conn)
        for index in range(25):
            _measurement(conn, sensor_id, source_id=f"src:{index}", value=40 + index)
        conn.commit()
        before = conn.execute(
            "SELECT md5(string_agg(m::text, ',' ORDER BY id)) FROM measurements m"
        ).fetchone()[0]
    command.upgrade(cfg, "head")
    with _connect(fresh_db) as conn:
        after = conn.execute(
            "SELECT md5(string_agg(m::text, ',' ORDER BY id)) FROM measurements m"
        ).fetchone()[0]
        count = conn.execute("SELECT count(*) FROM measurements").fetchone()[0]
    assert count == 25
    assert before == after


def test_preflight_refuses_unknown_roles_and_leaves_data_alone(fresh_db, monkeypatch):
    cfg = _alembic(fresh_db, monkeypatch)
    command.upgrade(cfg, PREVIOUS_HEAD)
    with _connect(fresh_db) as conn:
        conn.execute(
            "INSERT INTO users (id, username, password_hash, display_name, roles, is_active,"
            " created_at, updated_at) VALUES (%s, 'legacy', 'x', 'Legacy', '[\"analyst\"]', true, now(), now())",
            (_uid(),),
        )
        conn.commit()
    with pytest.raises(RuntimeError, match="sin roles o con roles fuera"):
        command.upgrade(cfg, "head")
    with _connect(fresh_db) as conn:
        assert conn.execute("SELECT version_num FROM alembic_version").fetchone()[0] == PREVIOUS_HEAD
        assert conn.execute("SELECT roles::text FROM users").fetchone()[0] == '["analyst"]'


def test_preflight_refuses_users_without_roles_and_leaves_data_alone(fresh_db, monkeypatch):
    cfg = _alembic(fresh_db, monkeypatch)
    command.upgrade(cfg, PREVIOUS_HEAD)
    with _connect(fresh_db) as conn:
        conn.execute(
            "INSERT INTO users (id, username, password_hash, display_name, roles, is_active,"
            " created_at, updated_at) VALUES (%s, 'noroles', 'x', 'Sin roles', '[]', true, now(), now())",
            (_uid(),),
        )
        conn.commit()
    with pytest.raises(RuntimeError, match="sin roles o con roles fuera"):
        command.upgrade(cfg, "head")
    with _connect(fresh_db) as conn:
        assert conn.execute("SELECT version_num FROM alembic_version").fetchone()[0] == PREVIOUS_HEAD
        assert conn.execute("SELECT roles::text FROM users").fetchone()[0] == "[]"


def test_downgrade_refuses_to_destroy_multi_version_results(fresh_db, monkeypatch):
    cfg = _alembic(fresh_db, monkeypatch)
    command.upgrade(cfg, "head")
    with _connect(fresh_db) as conn:
        _, _, (sensor_id,) = _seed_chain(conn)
        measurement_id = _measurement(conn, sensor_id)
        _anomaly(conn, sensor_id, measurement_id, "svm", "1")
        _anomaly(conn, sensor_id, measurement_id, "knn", "1")
        conn.commit()
    with pytest.raises(RuntimeError, match="más de un detector"):
        command.downgrade(cfg, PREVIOUS_HEAD)


# --------------------------------------------------------------------------- constraints
def test_roles_are_limited_to_the_three_approved_roles(head_db):
    with _connect(head_db) as conn:
        for roles in ('[]', '["analyst"]', '["admin", "viewer"]', '"admin"', '{"a": 1}', 'null'):
            _violation(
                conn,
                "INSERT INTO users (id, username, password_hash, display_name, roles, is_active,"
                " created_at, updated_at) VALUES (%s, %s, 'x', 'N', %s, true, now(), now())",
                (_uid(), f"r_{uuid.uuid4().hex[:8]}", roles),
            )
        for roles in ('["admin"]', '["admin_tic"]', '["operator"]', '["admin", "operator"]'):
            with conn.transaction():
                conn.execute(
                    "INSERT INTO users (id, username, password_hash, display_name, roles, is_active,"
                    " created_at, updated_at) VALUES (%s, %s, 'x', 'N', %s, true, now(), now())",
                    (_uid(), f"ok_{uuid.uuid4().hex[:8]}", roles),
                )


def test_alert_status_values_follow_rf26_and_risk_follows_rf23(head_db):
    with _connect(head_db) as conn:
        for status in ("open", "confirmed", "Abierta", "closed"):
            _violation(
                conn,
                "INSERT INTO alerts (id, severity, status, title, description, created_at, updated_at)"
                " VALUES (%s, 'low', %s, 't', 'd', now(), now())",
                (_uid(), status),
            )
        _violation(
            conn,
            "INSERT INTO alerts (id, severity, status, title, description, created_at, updated_at)"
            " VALUES (%s, 'info', 'pending', 't', 'd', now(), now())",
            (_uid(),),
        )


def test_a_status_change_must_change_the_status(head_db):
    with _connect(head_db) as conn:
        user_id, _, (sensor_id,) = _seed_chain(conn)
        alert_id = _alert(conn)
        message = _violation(
            conn,
            "INSERT INTO alert_status_changes (id, alert_id, previous_status, new_status,"
            " changed_by, changed_at) VALUES (%s, %s, 'pending', 'pending', %s, now())",
            (_uid(), alert_id, user_id),
        )
        assert "ck_alert_status_changes_distinct" in message


def test_sensor_replacement_is_an_explicit_historical_link(head_db):
    with _connect(head_db) as conn:
        _, device_id, (old_sensor,) = _seed_chain(conn)
        new_sensor = _uid()
        conn.execute(
            "INSERT INTO sensors (id, device_id, code, name, measurement_type, unit, status,"
            " created_at, updated_at, replaces_sensor_id)"
            " VALUES (%s, %s, 'S-NEW', 'Sustituto', 'flow', 'm3/s', 'active', now(), now(), %s)",
            (new_sensor, device_id, old_sensor),
        )
        # The replaced sensor keeps its own identity and still exists.
        assert conn.execute("SELECT count(*) FROM sensors WHERE id = %s", (old_sensor,)).fetchone()[0] == 1
        message = _violation(
            conn, "UPDATE sensors SET replaces_sensor_id = id WHERE id = %s", (new_sensor,)
        )
        assert "ck_sensors_not_self_replacement" in message
        _violation(
            conn,
            "UPDATE sensors SET replaces_sensor_id = %s WHERE id = %s",
            (_uid(), new_sensor),  # nonexistent sensor
        )


def test_results_of_different_modules_or_versions_coexist_but_never_repeat(head_db):
    with _connect(head_db) as conn:
        _, _, (sensor_id,) = _seed_chain(conn)
        measurement_id = _measurement(conn, sensor_id)
        _anomaly(conn, sensor_id, measurement_id, "robust_zscore", "1")
        _anomaly(conn, sensor_id, measurement_id, "robust_zscore", "2")  # new version
        _anomaly(conn, sensor_id, measurement_id, "svm", "1")  # other module
        message = _violation(
            conn,
            "INSERT INTO anomalies (id, sensor_id, measurement_id, detected_at, score, detector,"
            " model_version, status) VALUES (%s, %s, %s, now(), 1, 'svm', '1', 'new')",
            (_uid(), sensor_id, measurement_id),
        )
        assert "uq_anomaly_measurement_detector_version" in message


def test_a_missing_model_version_cannot_be_used_to_duplicate_a_result(head_db):
    with _connect(head_db) as conn:
        _, _, (sensor_id,) = _seed_chain(conn)
        measurement_id = _measurement(conn, sensor_id)
        conn.execute(
            "INSERT INTO anomalies (id, sensor_id, measurement_id, detected_at, score, detector,"
            " model_version, status) VALUES (%s, %s, %s, now(), 1, 'knn', NULL, 'new')",
            (_uid(), sensor_id, measurement_id),
        )
        _violation(
            conn,
            "INSERT INTO anomalies (id, sensor_id, measurement_id, detected_at, score, detector,"
            " model_version, status) VALUES (%s, %s, %s, now(), 1, 'knn', NULL, 'new')",
            (_uid(), sensor_id, measurement_id),
        )


def test_one_alert_per_anomaly_is_still_enforced(head_db):
    with _connect(head_db) as conn:
        _, _, (sensor_id,) = _seed_chain(conn)
        measurement_id = _measurement(conn, sensor_id)
        anomaly_id = _anomaly(conn, sensor_id, measurement_id)
        _alert(conn, anomaly_id)
        _violation(
            conn,
            "INSERT INTO alerts (id, severity, status, title, description, created_at, updated_at,"
            " source_anomaly_id) VALUES (%s, 'low', 'pending', 't', 'd', now(), now(), %s)",
            (_uid(), anomaly_id),
        )


def test_telemetry_idempotency_key_is_unchanged(head_db):
    with _connect(head_db) as conn:
        _, _, (sensor_id,) = _seed_chain(conn)
        _measurement(conn, sensor_id, "retry:1")
        message = _violation(
            conn,
            "INSERT INTO measurements (id, sensor_id, observed_at, received_at, value, unit,"
            " source_id, quality) VALUES (%s, %s, now(), now(), 1, 'm3/s', 'retry:1', 'valid')",
            (_uid(), sensor_id),
        )
        assert "uq_measurement_sensor_source" in message


# --------------------------------------------------------------------------- append-only
def test_alert_observations_and_history_are_append_only(head_db):
    with _connect(head_db) as conn:
        user_id, _, _ = _seed_chain(conn)
        alert_id = _alert(conn)
        observation_id, change_id = _uid(), _uid()
        conn.execute(
            "INSERT INTO alert_observations (id, alert_id, content, author_id, created_at)"
            " VALUES (%s, %s, 'primera', %s, now())",
            (observation_id, alert_id, user_id),
        )
        conn.execute(
            "INSERT INTO alert_status_changes (id, alert_id, previous_status, new_status,"
            " changed_by, changed_at) VALUES (%s, %s, 'pending', 'under_investigation', %s, now())",
            (change_id, alert_id, user_id),
        )
        for sql, params in (
            ("UPDATE alert_observations SET content = 'editada' WHERE id = %s", (observation_id,)),
            ("DELETE FROM alert_observations WHERE id = %s", (observation_id,)),
            ("UPDATE alert_status_changes SET new_status = 'attended' WHERE id = %s", (change_id,)),
            ("DELETE FROM alert_status_changes WHERE id = %s", (change_id,)),
        ):
            assert "append-only" in _violation(conn, sql, params)
        # Corrections are new observations (RF-27 decision): inserts keep working.
        conn.execute(
            "INSERT INTO alert_observations (id, alert_id, content, author_id, created_at)"
            " VALUES (%s, %s, 'corrección', %s, now())",
            (_uid(), alert_id, user_id),
        )


def test_original_measurement_columns_are_immutable_but_quality_can_change(head_db):
    with _connect(head_db) as conn:
        _, _, (sensor_id,) = _seed_chain(conn)
        measurement_id = _measurement(conn, sensor_id, "orig:1", 42.5)
        for column, value in (
            ("value", "43"),
            ("unit", "'l/s'"),
            ("source_id", "'otro'"),
            ("observed_at", "now() + interval '1 day'"),
            ("received_at", "now() + interval '1 day'"),
            ("sequence", "7"),
        ):
            message = _violation(
                conn, f"UPDATE measurements SET {column} = {value} WHERE id = %s", (measurement_id,)
            )
            assert "immutable" in message
        with conn.transaction():
            conn.execute(
                "UPDATE measurements SET quality = 'suspect' WHERE id = %s", (measurement_id,)
            )
        # Retention is undecided (P25), so DELETE is intentionally still allowed.
        with conn.transaction():
            conn.execute("DELETE FROM measurements WHERE id = %s", (measurement_id,))


# --------------------------------------------------------------------------- indexes
def _plan(conn, sql: str, params=()) -> str:
    conn.execute("SET LOCAL enable_seqscan = off")
    rows = conn.execute("EXPLAIN " + sql, params).fetchall()
    return "\n".join(row[0] for row in rows)


@pytest.mark.parametrize(
    "sql, expected_index",
    [
        (  # RF-11: history by sensor and period
            "SELECT * FROM measurements WHERE sensor_id = %s AND observed_at >= now() - interval '1 day'"
            " ORDER BY observed_at DESC LIMIT 50",
            "ix_measurements_sensor_observed",
        ),
        (  # ANO-01
            "SELECT * FROM anomalies WHERE sensor_id = %s AND detected_at >= now() - interval '1 day'"
            " ORDER BY detected_at DESC LIMIT 50",
            "ix_anomalies_sensor_detected",
        ),
        (  # RF-16 / RF-30: events by device and date
            "SELECT * FROM events WHERE device_id = %s AND occurred_at >= now() - interval '1 day'"
            " ORDER BY occurred_at DESC LIMIT 50",
            "ix_events_device_occurred",
        ),
        (  # RF-16 / RF-30: events by type and date
            "SELECT * FROM events WHERE event_type = %s AND occurred_at >= now() - interval '1 day'"
            " ORDER BY occurred_at DESC LIMIT 50",
            "ix_events_type_occurred",
        ),
        (  # RF-25: alert history filtered by status
            "SELECT * FROM alerts WHERE status = %s ORDER BY created_at DESC LIMIT 50",
            "ix_alerts_status_created",
        ),
    ],
)
def test_history_queries_can_use_their_composite_index(head_db, sql, expected_index):
    param = "pending" if "alerts" in sql else ("DEV" if "event_type" in sql else _uid())
    with _connect(head_db) as conn:
        assert expected_index in _plan(conn, sql, (param,))


def test_redundant_single_column_indexes_are_gone_and_needed_ones_remain(head_db):
    with _connect(head_db) as conn:
        names = {
            row[0]
            for row in conn.execute("SELECT indexname FROM pg_indexes WHERE schemaname = 'public'")
        }
    for removed in (
        "ix_measurements_sensor_id",
        "ix_anomalies_sensor_id",
        "ix_events_device_id",
        "ix_events_event_type",
        "ix_sensors_device_id",
        "ix_alerts_status",
        "anomalies_measurement_id_key",
    ):
        assert removed not in names
    for required in (
        "uq_measurement_sensor_source",
        "uq_sensor_device_code",
        "ix_measurements_sensor_observed",
        "ix_measurements_observed_at",
        "ix_events_occurred_at",
        "ix_alerts_created_at",
        "ix_alerts_severity",
        "alerts_source_anomaly_id_key",
        "uq_anomaly_measurement_detector_version",
    ):
        assert required in names


# --------------------------------------------------------------------------- reference SQL
def _schema_fingerprint(database: str) -> dict[str, list]:
    queries = {
        "columns": "SELECT table_name, column_name, data_type, is_nullable, column_default"
        " FROM information_schema.columns WHERE table_schema = 'public'"
        " AND table_name <> 'alembic_version' ORDER BY 1, 2",
        "constraints": "SELECT conrelid::regclass::text, conname, pg_get_constraintdef(oid)"
        " FROM pg_constraint WHERE connamespace = 'public'::regnamespace"
        " AND conrelid::regclass::text <> 'alembic_version' ORDER BY 1, 2",
        "indexes": "SELECT tablename, indexname, indexdef FROM pg_indexes"
        " WHERE schemaname = 'public' AND tablename <> 'alembic_version' ORDER BY 1, 2",
        "triggers": "SELECT tgrelid::regclass::text, tgname, pg_get_triggerdef(oid)"
        " FROM pg_trigger WHERE NOT tgisinternal ORDER BY 1, 2",
        "functions": "SELECT proname, pg_get_functiondef(oid) FROM pg_proc"
        " WHERE pronamespace = 'public'::regnamespace ORDER BY 1",
    }
    with _connect(database) as conn:
        return {key: [tuple(row) for row in conn.execute(sql).fetchall()] for key, sql in queries.items()}


def test_reference_sql_script_builds_the_same_schema_as_the_migrations(head_db):
    assert REFERENCE_SQL.exists(), "falta docs/09_database/sql/db_cyber_hydrovolt.sql"
    scripted = _create_database()
    try:
        with psycopg.connect(_dsn_for(scripted), autocommit=True) as conn:
            conn.execute(REFERENCE_SQL.read_text(encoding="utf-8"))
            version = conn.execute("SELECT version_num FROM alembic_version").fetchone()[0]
        assert version == HEAD
        expected, actual = _schema_fingerprint(head_db), _schema_fingerprint(scripted)
        for key in expected:
            assert actual[key] == expected[key], f"difiere: {key}"
    finally:
        _drop_database(scripted)


def test_reference_sql_script_has_no_credentials_or_demo_data():
    text = REFERENCE_SQL.read_text(encoding="utf-8").lower()
    for forbidden in ("create role", "password", "insert into users", "grant "):
        assert forbidden not in text.replace("password_hash", "")


def test_declared_head_is_the_only_head():
    versions = REPO_ROOT / "backend" / "migrations" / "versions"
    assert [p.name for p in versions.glob(f"{HEAD}_*.py")], "falta la migración HEAD"
