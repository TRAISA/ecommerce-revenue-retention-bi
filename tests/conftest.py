"""Shared fixtures. Database tests build the warehouse from data/sample in a separate test DB,
so they never touch the full-size warehouse that `make run` builds."""

from __future__ import annotations

import os

import psycopg
import pytest

from retention_bi.config import db_settings
from retention_bi.pipeline import build_warehouse
from tests.helpers import SAMPLE_DIR

TEST_DB = "maplecart_test"


def _server_reachable() -> bool:
    try:
        with psycopg.connect(db_settings().conninfo("postgres"), connect_timeout=3):
            return True
    except psycopg.OperationalError:
        return False


@pytest.fixture(scope="session")
def test_conninfo() -> str:
    """Connection string for the test database, created on first use."""
    if not _server_reachable():
        if os.getenv("REQUIRE_DB") == "1":
            pytest.fail("PostgreSQL is required (REQUIRE_DB=1) but is not reachable")
        pytest.skip("PostgreSQL is not running; start it with `make setup`")
    settings = db_settings()
    with psycopg.connect(settings.conninfo("postgres"), autocommit=True) as conn:
        exists = conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (TEST_DB,)).fetchone()
        if not exists:
            conn.execute(f"CREATE DATABASE {TEST_DB}")
    return settings.conninfo(TEST_DB)


@pytest.fixture(scope="session")
def load_counts(test_conninfo: str) -> dict[str, int]:
    """Build the warehouse from the committed sample once per test session."""
    return build_warehouse(test_conninfo, SAMPLE_DIR)


@pytest.fixture(scope="session")
def db(test_conninfo: str, load_counts: dict[str, int]):
    """A read connection to the freshly built test warehouse."""
    with psycopg.connect(test_conninfo) as conn:
        yield conn
