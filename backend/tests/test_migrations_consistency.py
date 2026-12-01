"""Static guard: Alembic must create every table declared by the ORM.

The suite runs on SQLite with ``Base.metadata.create_all``, so it cannot detect
a table that exists in ``backend/models.py`` but is missing from the migrations.
This check compares the migration sources with the ORM metadata and would have
caught the missing ``revoked_tokens`` table.
"""

from __future__ import annotations

import re
from pathlib import Path

from backend import models  # noqa: F401  (register ORM metadata)
from backend.database import Base

VERSIONS = Path(__file__).resolve().parents[1] / "migrations" / "versions"

_CREATE_TABLE = re.compile(
    r"op\.create_table\(\s*[\"']([A-Za-z0-9_]+)[\"']",
)
_REVISION = re.compile(r"^revision:\s*str\s*=\s*[\"']([^\"']+)[\"']", re.MULTILINE)
_DOWN_REVISION = re.compile(
    r"^down_revision:\s*[^=]+=\s*(?:None|[\"']([^\"']+)[\"'])",
    re.MULTILINE,
)


def _sources() -> dict[str, str]:
    return {
        path.name: path.read_text(encoding="utf-8")
        for path in sorted(VERSIONS.glob("*.py"))
    }


def test_every_orm_table_is_created_by_a_migration() -> None:
    created: set[str] = set()
    for text in _sources().values():
        created.update(_CREATE_TABLE.findall(text))
    assert created == set(Base.metadata.tables)


def test_no_table_is_created_twice() -> None:
    seen: dict[str, str] = {}
    duplicates: list[str] = []
    for name, text in _sources().items():
        for table in _CREATE_TABLE.findall(text):
            if table in seen:
                duplicates.append(f"{table} ({seen[table]} and {name})")
            seen[table] = name
    assert duplicates == []


def test_revision_chain_has_a_single_head() -> None:
    revisions: dict[str, str | None] = {}
    for text in _sources().values():
        revision = _REVISION.search(text)
        down = _DOWN_REVISION.search(text)
        assert revision is not None, "migration without a revision id"
        revisions[revision.group(1)] = down.group(1) if down else None

    parents = {down for down in revisions.values() if down is not None}
    assert parents <= set(revisions), "down_revision points to a missing revision"
    heads = set(revisions) - parents
    assert len(heads) == 1, f"expected one head, found {sorted(heads)}"


def test_revoked_tokens_migration_matches_the_orm_columns() -> None:
    text = _sources()["b5e7c1a94d20_revoked_tokens.py"]
    for column in ("jti", "expires_at", "revoked_at"):
        assert re.search(
            rf"sa\.Column\(\s*[\"']{column}[\"']", text
        ), f"revoked_tokens migration is missing {column}"
