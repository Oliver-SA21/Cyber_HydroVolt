"""Security configuration checks (RNF-06).

The database URL must not embed credentials in the source code. Tests may set
``CHV_DATABASE_URL`` in the environment, but the shipped default and the
Alembic fallback must remain credential-free.
"""

from __future__ import annotations

from pathlib import Path

from backend.config import Settings

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_default_database_url_has_no_credentials() -> None:
    default = Settings.model_fields["database_url"].default
    assert default
    assert "@" not in default


def test_alembic_ini_does_not_embed_credentials() -> None:
    text = (REPO_ROOT / "alembic.ini").read_text(encoding="utf-8")
    url_line = next(
        line.strip()
        for line in text.splitlines()
        if line.strip().startswith("sqlalchemy.url")
    )
    assert "@" not in url_line
