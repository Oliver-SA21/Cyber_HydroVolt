"""integrity, technical emitters and outbox retry columns

Revision ID: 7c2d4f6a9b10
Revises: 3fbe13d0efed
Create Date: 2026-11-29 00:00:00.000000

This revision aligns the ORM with the API contract. It does not modify or
replace the reference SQL asset in ``docs/09_database/sql`` and it does not
choose the official model (pending decision 18).
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "7c2d4f6a9b10"
down_revision: str | None = "3fbe13d0efed"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "technical_emitters",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("key_hash", sa.Text(), nullable=False),
        sa.Column("scopes", sa.JSON(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_technical_emitters_code"),
        "technical_emitters",
        ["code"],
        unique=True,
    )

    op.add_column(
        "outbox_messages",
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column("outbox_messages", sa.Column("last_error", sa.Text(), nullable=True))
    op.create_index(
        op.f("ix_outbox_messages_available_at"),
        "outbox_messages",
        ["available_at"],
        unique=False,
    )

    op.create_check_constraint(
        "ck_devices_status",
        "devices",
        "status IN ('active', 'inactive', 'maintenance')",
    )
    op.create_check_constraint(
        "ck_sensors_status",
        "sensors",
        "status IN ('active', 'inactive', 'maintenance')",
    )
    op.create_check_constraint(
        "ck_measurements_quality",
        "measurements",
        "quality IN ('valid', 'invalid', 'suspect')",
    )
    op.create_check_constraint(
        "ck_events_severity",
        "events",
        "severity IN ('info', 'low', 'medium', 'high', 'critical')",
    )
    op.create_check_constraint(
        "ck_anomalies_status",
        "anomalies",
        "status IN ('new', 'reviewed', 'dismissed')",
    )
    op.create_check_constraint(
        "ck_alerts_severity",
        "alerts",
        "severity IN ('low', 'medium', 'high', 'critical')",
    )
    op.create_check_constraint(
        "ck_alerts_status",
        "alerts",
        "status IN ('pending', 'under_investigation', 'attended')",
    )
    op.create_check_constraint(
        "ck_alert_status_changes_previous",
        "alert_status_changes",
        "previous_status IN ('pending', 'under_investigation', 'attended')",
    )
    op.create_check_constraint(
        "ck_alert_status_changes_new",
        "alert_status_changes",
        "new_status IN ('pending', 'under_investigation', 'attended')",
    )
    op.create_check_constraint(
        "ck_reports_type",
        "reports",
        "report_type IN ('telemetry', 'events', 'anomalies', 'alerts')",
    )
    op.create_check_constraint(
        "ck_reports_status",
        "reports",
        "status IN ('queued', 'running', 'completed', 'failed')",
    )
    op.create_check_constraint(
        "ck_reports_format",
        "reports",
        "format IN ('json', 'csv')",
    )
    op.create_check_constraint(
        "ck_outbox_messages_attempts",
        "outbox_messages",
        "attempts >= 0",
    )
    op.create_check_constraint(
        "ck_simulation_state_status",
        "simulation_state",
        "status IN ('stopped', 'running')",
    )

    op.create_index(
        "ix_measurements_sensor_observed",
        "measurements",
        ["sensor_id", "observed_at"],
        unique=False,
    )
    op.create_index(
        "ix_alerts_status_created",
        "alerts",
        ["status", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_reports_status_created",
        "reports",
        ["status", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_reports_status_created", table_name="reports")
    op.drop_index("ix_alerts_status_created", table_name="alerts")
    op.drop_index("ix_measurements_sensor_observed", table_name="measurements")

    op.drop_constraint("ck_simulation_state_status", "simulation_state", type_="check")
    op.drop_constraint("ck_outbox_messages_attempts", "outbox_messages", type_="check")
    op.drop_constraint("ck_reports_format", "reports", type_="check")
    op.drop_constraint("ck_reports_status", "reports", type_="check")
    op.drop_constraint("ck_reports_type", "reports", type_="check")
    op.drop_constraint(
        "ck_alert_status_changes_new", "alert_status_changes", type_="check"
    )
    op.drop_constraint(
        "ck_alert_status_changes_previous", "alert_status_changes", type_="check"
    )
    op.drop_constraint("ck_alerts_status", "alerts", type_="check")
    op.drop_constraint("ck_alerts_severity", "alerts", type_="check")
    op.drop_constraint("ck_anomalies_status", "anomalies", type_="check")
    op.drop_constraint("ck_events_severity", "events", type_="check")
    op.drop_constraint("ck_measurements_quality", "measurements", type_="check")
    op.drop_constraint("ck_sensors_status", "sensors", type_="check")
    op.drop_constraint("ck_devices_status", "devices", type_="check")

    op.drop_index(
        op.f("ix_outbox_messages_available_at"), table_name="outbox_messages"
    )
    op.drop_column("outbox_messages", "last_error")
    op.drop_column("outbox_messages", "available_at")

    op.drop_index(
        op.f("ix_technical_emitters_code"), table_name="technical_emitters"
    )
    op.drop_table("technical_emitters")
