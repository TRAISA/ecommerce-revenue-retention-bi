"""Load the generator's CSV files into the PostgreSQL staging schema."""

from __future__ import annotations

from pathlib import Path

import psycopg

from retention_bi.config import SQL_DIR
from retention_bi.db import run_sql_file

# Load order does not matter for staging (no foreign keys), but a fixed order keeps logs readable.
TABLES = ("customers", "sellers", "products", "orders", "order_items", "payments", "reviews")


def load_staging(conn: psycopg.Connection, source: Path) -> dict[str, int]:
    """Recreate the staging schema and bulk-load every CSV with COPY.

    `HEADER MATCH` makes PostgreSQL check that each file's header matches the table's columns,
    so a renamed or reordered column fails loudly instead of loading into the wrong place.
    Returns the number of rows loaded per table.
    """
    run_sql_file(conn, SQL_DIR / "ddl" / "staging.sql")
    counts = {}
    for table in TABLES:
        path = source / f"{table}.csv"
        if not path.exists():
            raise FileNotFoundError(f"missing {path}; run `make data` first")
        sql = f"COPY staging.{table} FROM STDIN WITH (FORMAT csv, HEADER MATCH)"
        with path.open("rb") as f, conn.cursor().copy(sql) as copy:
            while chunk := f.read(1 << 16):
                copy.write(chunk)
        counts[table] = conn.execute(f"SELECT COUNT(*) FROM staging.{table}").fetchone()[0]
    return counts
