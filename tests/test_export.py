"""The CSV export is the contract with Power BI: every file present, keys typed as integers."""

from __future__ import annotations

import pandas as pd
import pytest

from retention_bi.export import KPI_VIEWS, STAR_TABLES, export_all
from tests.helpers import TEST_DB, scalar

pytestmark = pytest.mark.db


@pytest.fixture(scope="module")
def exported(db, tmp_path_factory):
    out = tmp_path_factory.mktemp("export")
    written = export_all(database=TEST_DB, out_dir=out)
    return out, written


def test_every_table_and_view_is_exported(exported):
    out, written = exported
    for name in STAR_TABLES:
        assert (out / "star" / f"{name}.csv").exists()
    for name in KPI_VIEWS:
        assert (out / "kpi" / f"{name}.csv").exists()
    assert len(written) == len(STAR_TABLES) + len(KPI_VIEWS)


def test_fact_row_counts_match_the_warehouse(db, exported):
    _, written = exported
    assert written["star/fact_orders"] == scalar(db, "SELECT COUNT(*) FROM marts.fact_orders")
    assert written["star/fact_order_items"] == scalar(
        db, "SELECT COUNT(*) FROM marts.fact_order_items"
    )


def test_nullable_keys_are_written_as_whole_numbers(exported):
    out, _ = exported
    raw = (out / "star" / "fact_orders.csv").read_text().splitlines()
    header = raw[0].split(",")
    col = header.index("payment_type_key")
    values = {line.split(",")[col] for line in raw[1:]}
    assert not any(v.endswith(".0") for v in values)


def test_money_has_two_decimals(exported):
    out, _ = exported
    prices = pd.read_csv(out / "star" / "fact_order_items.csv", dtype=str)["unit_price"]
    assert prices.str.match(r"^\d+\.\d{2}$").all()
