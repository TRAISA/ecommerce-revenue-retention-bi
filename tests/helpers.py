"""Helpers shared by the test modules."""

from __future__ import annotations

import psycopg

from retention_bi.config import DATA_DIR

SAMPLE_DIR = DATA_DIR / "sample"
TEST_DB = "maplecart_test"  # separate from the full-size warehouse that `make run` builds


def scalar(conn: psycopg.Connection, sql: str):
    """Run a query that returns one value."""
    return conn.execute(sql).fetchone()[0]
