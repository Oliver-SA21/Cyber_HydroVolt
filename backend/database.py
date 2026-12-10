"""SQLAlchemy engine, session factory and FastAPI dependency."""

from __future__ import annotations

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool

from .config import Settings


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


def build_engine(settings: Settings):
    connect_args: dict[str, object] = {}
    engine_kwargs: dict[str, object] = {}
    if settings.database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
        if ":memory:" in settings.database_url or settings.database_url.rstrip("/") in {
            "sqlite:",
            "sqlite+pysqlite:",
        }:
            # One shared connection is required for an in-memory SQLite test DB.
            engine_kwargs["poolclass"] = StaticPool
    engine = create_engine(
        settings.database_url,
        echo=settings.sql_echo,
        pool_pre_ping=True,
        connect_args=connect_args,
        **engine_kwargs,
    )
    if settings.database_url.startswith("sqlite") and "poolclass" not in engine_kwargs:
        # Not for the in-memory test database: its StaticPool shares ONE connection
        # between concurrent sessions (HTTP request + open WebSocket), which cannot
        # hold independent explicit transactions.
        _make_sqlite_savepoints_transactional(engine)
    return engine


def _make_sqlite_savepoints_transactional(engine) -> None:
    """Make ``Session.begin_nested()`` roll back correctly on SQLite.

    By default pysqlite does not emit ``BEGIN`` until the first DML statement, so a
    SAVEPOINT opened earlier becomes the outermost transaction and its ``RELEASE``
    commits it: a later ``rollback()`` of the session no longer undoes it. That makes
    SQLite test runs behave differently from PostgreSQL for any code that uses
    SAVEPOINTs (telemetry deduplication, logout revocation). This is the recipe from
    the SQLAlchemy documentation ("Serializable isolation / Savepoints / Transactional
    DDL" for pysqlite). It only affects file-based SQLite engines; PostgreSQL and the
    shared-connection in-memory test database are untouched.
    """

    @event.listens_for(engine, "connect")
    def _disable_pysqlite_implicit_begin(dbapi_connection, connection_record):
        dbapi_connection.isolation_level = None

    @event.listens_for(engine, "begin")
    def _emit_begin(connection):
        connection.exec_driver_sql("BEGIN")


def build_session_factory(engine):
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, class_=Session)
