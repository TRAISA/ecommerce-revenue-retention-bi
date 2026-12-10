"""Small helpers for talking to PostgreSQL."""

from __future__ import annotations

from pathlib import Path

import psycopg
from sqlalchemy import Engine, create_engine

from retention_bi.config import db_settings


def connect(conninfo: str | None = None, autocommit: bool = False) -> psycopg.Connection:
    """Open a psycopg connection (defaults to the warehouse database from settings)."""
    return psycopg.connect(conninfo or db_settings().conninfo(), autocommit=autocommit)


def engine(database: str | None = None) -> Engine:
    """SQLAlchemy engine, used where pandas needs one (reading query results)."""
    return create_engine(db_settings().sqlalchemy_url(database))


def run_sql_file(conn: psycopg.Connection, path: Path) -> None:
    """Run every statement in a .sql file. Statements without parameters can be sent together."""
    conn.execute(path.read_text(encoding="utf-8"))
