"""Build the warehouse end to end: load staging, run transforms, create KPI views.

Usage:
    python -m retention_bi.pipeline --source data/raw
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

from retention_bi.config import SQL_DIR
from retention_bi.db import connect, run_sql_file
from retention_bi.load import load_staging


def sql_steps() -> list[Path]:
    """Transform files first, then analysis views, each in file-name order (01_, 02_, ...)."""
    return sorted((SQL_DIR / "transforms").glob("*.sql")) + sorted(
        (SQL_DIR / "analysis").glob("*.sql")
    )


def build_warehouse(conninfo: str | None, source: Path, verbose: bool = False) -> dict[str, int]:
    """Rebuild everything from the CSVs in `source` inside one transaction.

    If any step fails, the whole build rolls back and the previous warehouse stays intact.
    """
    log = print if verbose else (lambda *_: None)
    with connect(conninfo) as conn:
        started = time.perf_counter()
        counts = load_staging(conn, source)
        for table, n in counts.items():
            log(f"  staging.{table:<12} {n:>7,} rows")
        for step in sql_steps():
            t0 = time.perf_counter()
            run_sql_file(conn, step)
            label = f"{step.parent.name}/{step.name}"
            log(f"  {label:<46} {time.perf_counter() - t0:5.2f}s")
        log(f"built in {time.perf_counter() - started:.1f}s")
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", type=Path, default=Path("data/raw"))
    args = parser.parse_args()
    build_warehouse(None, args.source, verbose=True)


if __name__ == "__main__":
    main()
