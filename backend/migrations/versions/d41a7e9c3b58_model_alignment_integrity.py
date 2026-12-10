"""model alignment: sensor replacement, AI result versions, integrity, indexes

Revision ID: d41a7e9c3b58
Revises: b5e7c1a94d20
Create Date: 2026-12-08 00:00:00.000000

Aligns the PostgreSQL schema with the approved documentation (sections 1.7 and
2.1.3 of the official project document). Every change is additive or relaxing;
no table, column or row of the previous revisions is removed or rewritten, and
no data is deleted. If existing data would violate a new rule, the migration
stops with an explicit message instead of altering that data.

Portable changes (the ORM in ``backend/models.py`` declares them):

* ``sensors.replaces_sensor_id``: explicit historical link to a replaced sensor.
* ``anomalies``: uniqueness changes from ``measurement_id`` to
  ``(measurement_id, detector, coalesce(model_version, ''))`` so that results of
  different modules or model versions are preserved side by side.
* ``alert_status_changes``: a status transition must change the status.
* Composite indexes for the history queries of RF-11, RF-16, RF-25 and RF-30.
  Single-column indexes that were strict prefixes of another index are dropped.

PostgreSQL-only protections (not expressible in SQLite, hence not in the ORM):

* ``users.roles`` is a non-empty array that can only contain ``admin``,
  ``admin_tic`` and ``operator`` (RF-03; no fourth role, no user without roles).
* ``alert_observations`` and ``alert_status_changes`` are append-only (RF-26,
  RF-27, RNF-05, RNF-14).
* The original columns of ``measurements`` cannot be modified (approved
  decision "se conservan las mediciones originales"; RNF-14). ``quality`` stays
  updatable and DELETE stays allowed because the retention policy is pending
  (P25).
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import context, op

revision: str = "d41a7e9c3b58"
down_revision: str | None = "b5e7c1a94d20"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ALLOWED_ROLES = '["admin", "admin_tic", "operator"]'
ROLES_ALLOWED_SQL = (
    "jsonb_typeof(roles::jsonb) = 'array' "
    "AND jsonb_array_length(roles::jsonb) > 0 "
    f"AND roles::jsonb <@ '{ALLOWED_ROLES}'::jsonb"
)
IMMUTABLE_MEASUREMENT_COLUMNS = (
    "id",
    "sensor_id",
    "observed_at",
    "received_at",
    "value",
    "unit",
    "source_id",
    "sequence",
)


def _is_postgresql() -> bool:
    # Works online and in ``--sql`` (offline) mode.
    return op.get_context().dialect.name == "postgresql"


def _fail(message: str) -> None:
    raise RuntimeError(f"[d41a7e9c3b58] {message} No se modificó ningún dato.")


def _unique_constraint_name(table: str, columns: list[str]) -> str | None:
    if context.is_offline_mode():
        # Generating the reference script from base: PostgreSQL named the unnamed
        # unique constraint of the initial revision after its column.
        return f"{table}_{columns[0]}_key"
    inspector = sa.inspect(op.get_bind())
    for item in inspector.get_unique_constraints(table):
        if item["column_names"] == columns:
            return item["name"]
    return None


def upgrade() -> None:
    # ---- pre-flight checks: never "fix" data silently -----------------------
    # (skipped when only generating SQL: there is no database to inspect)
    if not context.is_offline_mode():
        bind = op.get_bind()
        bad = bind.scalar(
            sa.text(
                "SELECT count(*) FROM alert_status_changes "
                "WHERE previous_status = new_status"
            )
        )
        if bad:
            _fail(
                f"Hay {bad} filas de alert_status_changes con estado anterior igual al "
                "nuevo; revíselas antes de aplicar ck_alert_status_changes_distinct."
            )
        if _is_postgresql():
            bad = bind.scalar(
                sa.text(
                    f"SELECT count(*) FROM users WHERE NOT ({ROLES_ALLOWED_SQL})"
                )
            )
            if bad:
                _fail(
                    f"Hay {bad} usuarios sin roles o con roles fuera de admin, admin_tic "
                    "y operator; corríjalos antes de aplicar ck_users_roles_allowed."
                )

    # ---- sensors: explicit replacement history ------------------------------
    op.add_column(
        "sensors", sa.Column("replaces_sensor_id", sa.Uuid(), nullable=True)
    )
    op.create_foreign_key(
        "fk_sensors_replaces_sensor_id",
        "sensors",
        "sensors",
        ["replaces_sensor_id"],
        ["id"],
    )
    op.create_index(
        op.f("ix_sensors_replaces_sensor_id"),
        "sensors",
        ["replaces_sensor_id"],
        unique=False,
    )
    op.create_check_constraint(
        "ck_sensors_not_self_replacement",
        "sensors",
        "replaces_sensor_id IS NULL OR replaces_sensor_id <> id",
    )
    op.drop_index(op.f("ix_sensors_device_id"), table_name="sensors")

    # ---- anomalies: preserve results of different modules / versions --------
    legacy_unique = _unique_constraint_name("anomalies", ["measurement_id"])
    if legacy_unique is not None:
        op.drop_constraint(legacy_unique, "anomalies", type_="unique")
    op.create_index(
        "uq_anomaly_measurement_detector_version",
        "anomalies",
        ["measurement_id", "detector", sa.text("coalesce(model_version, '')")],
        unique=True,
    )
    op.create_index(
        "ix_anomalies_sensor_detected",
        "anomalies",
        ["sensor_id", "detected_at"],
        unique=False,
    )
    op.drop_index(op.f("ix_anomalies_sensor_id"), table_name="anomalies")

    # ---- events: RF-16 / RF-30 filters (date, device, type) -----------------
    op.create_index(
        "ix_events_device_occurred",
        "events",
        ["device_id", "occurred_at"],
        unique=False,
    )
    op.create_index(
        "ix_events_type_occurred",
        "events",
        ["event_type", "occurred_at"],
        unique=False,
    )
    op.drop_index(op.f("ix_events_device_id"), table_name="events")
    op.drop_index(op.f("ix_events_event_type"), table_name="events")

    # ---- redundant prefixes -------------------------------------------------
    op.drop_index(op.f("ix_measurements_sensor_id"), table_name="measurements")
    op.drop_index(op.f("ix_alerts_status"), table_name="alerts")

    # ---- alert history -------------------------------------------------------
    op.create_check_constraint(
        "ck_alert_status_changes_distinct",
        "alert_status_changes",
        "previous_status <> new_status",
    )

    if not _is_postgresql():
        return

    # ---- PostgreSQL-only protections -----------------------------------------
    op.execute(
        "ALTER TABLE users ADD CONSTRAINT ck_users_roles_allowed CHECK ("
        f"{ROLES_ALLOWED_SQL})"
    )

    op.execute(
        """
        CREATE FUNCTION chv_forbid_row_change() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION '% on table % is not allowed: the table is append-only',
                TG_OP, TG_TABLE_NAME
                USING ERRCODE = 'integrity_constraint_violation';
        END;
        $$
        """
    )
    for table in ("alert_observations", "alert_status_changes"):
        op.execute(
            f"CREATE TRIGGER trg_{table}_append_only "
            f"BEFORE UPDATE OR DELETE ON {table} "
            "FOR EACH ROW EXECUTE FUNCTION chv_forbid_row_change()"
        )

    changed = " OR ".join(
        f"NEW.{column} IS DISTINCT FROM OLD.{column}"
        for column in IMMUTABLE_MEASUREMENT_COLUMNS
    )
    op.execute(
        f"""
        CREATE FUNCTION chv_protect_measurement_original() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            IF {changed} THEN
                RAISE EXCEPTION
                    'the original columns of measurements are immutable (id %)', OLD.id
                    USING ERRCODE = 'integrity_constraint_violation';
            END IF;
            RETURN NEW;
        END;
        $$
        """
    )
    op.execute(
        "CREATE TRIGGER trg_measurements_original_immutable "
        "BEFORE UPDATE ON measurements "
        "FOR EACH ROW EXECUTE FUNCTION chv_protect_measurement_original()"
    )


def downgrade() -> None:
    if _is_postgresql():
        op.execute(
            "DROP TRIGGER IF EXISTS trg_measurements_original_immutable ON measurements"
        )
        op.execute("DROP FUNCTION IF EXISTS chv_protect_measurement_original()")
        for table in ("alert_observations", "alert_status_changes"):
            op.execute(f"DROP TRIGGER IF EXISTS trg_{table}_append_only ON {table}")
        op.execute("DROP FUNCTION IF EXISTS chv_forbid_row_change()")
        op.execute("ALTER TABLE users DROP CONSTRAINT IF EXISTS ck_users_roles_allowed")

    if not context.is_offline_mode():
        bad = op.get_bind().scalar(
            sa.text(
                "SELECT count(*) FROM ("
                "SELECT measurement_id FROM anomalies WHERE measurement_id IS NOT NULL "
                "GROUP BY measurement_id HAVING count(*) > 1) AS repeated"
            )
        )
        if bad:
            _fail(
                f"{bad} mediciones tienen resultados de más de un detector o versión; "
                "restaurar la unicidad por measurement_id los destruiría."
            )

    op.drop_constraint(
        "ck_alert_status_changes_distinct", "alert_status_changes", type_="check"
    )

    op.create_index(op.f("ix_alerts_status"), "alerts", ["status"], unique=False)
    op.create_index(
        op.f("ix_measurements_sensor_id"), "measurements", ["sensor_id"], unique=False
    )

    op.create_index(
        op.f("ix_events_event_type"), "events", ["event_type"], unique=False
    )
    op.create_index(op.f("ix_events_device_id"), "events", ["device_id"], unique=False)
    op.drop_index("ix_events_type_occurred", table_name="events")
    op.drop_index("ix_events_device_occurred", table_name="events")

    op.create_index(
        op.f("ix_anomalies_sensor_id"), "anomalies", ["sensor_id"], unique=False
    )
    op.drop_index("ix_anomalies_sensor_detected", table_name="anomalies")
    op.drop_index("uq_anomaly_measurement_detector_version", table_name="anomalies")
    op.create_unique_constraint(
        "anomalies_measurement_id_key", "anomalies", ["measurement_id"]
    )

    op.create_index(
        op.f("ix_sensors_device_id"), "sensors", ["device_id"], unique=False
    )
    op.drop_constraint("ck_sensors_not_self_replacement", "sensors", type_="check")
    op.drop_index(op.f("ix_sensors_replaces_sensor_id"), table_name="sensors")
    op.drop_constraint("fk_sensors_replaces_sensor_id", "sensors", type_="foreignkey")
    op.drop_column("sensors", "replaces_sensor_id")
