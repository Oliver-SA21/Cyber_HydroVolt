"""revoked tokens table

Revision ID: b5e7c1a94d20
Revises: 7c2d4f6a9b10
Create Date: 2026-12-01 00:00:00.000000

``backend/models.py`` declares ``RevokedToken`` and ``backend/security.py``
queries it on every authenticated request and on every WebSocket command.
Without this revision a database created only with Alembic lacks the table and
all authenticated traffic fails with "relation does not exist".

This revision only creates the table declared by the ORM. The HTTP logout
endpoint (AUTH-03) and the REST/WebSocket revocation checks are implemented
separately in the authentication router and security module. The endpoint
revokes only the credential that authenticated the request, preserving
independent sessions belonging to the same user.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b5e7c1a94d20"
down_revision: str | None = "7c2d4f6a9b10"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "revoked_tokens",
        sa.Column("jti", sa.String(length=36), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("jti"),
    )
    op.create_index(
        op.f("ix_revoked_tokens_expires_at"),
        "revoked_tokens",
        ["expires_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_revoked_tokens_expires_at"),
        table_name="revoked_tokens",
    )
    op.drop_table("revoked_tokens")
