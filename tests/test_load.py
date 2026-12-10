"""The staging load must bring every CSV row across, unchanged."""

from __future__ import annotations

import pandas as pd
import pytest

from retention_bi.load import TABLES
from tests.helpers import SAMPLE_DIR, scalar

pytestmark = pytest.mark.db


@pytest.mark.parametrize("table", TABLES)
def test_staging_row_counts_match_csv(load_counts, table):
    expected = len(pd.read_csv(SAMPLE_DIR / f"{table}.csv"))
    assert load_counts[table] == expected


def test_money_survives_the_load(db):
    csv = pd.read_csv(SAMPLE_DIR / "payments.csv")["payment_value"].sum()
    loaded = scalar(db, "SELECT SUM(payment_value) FROM staging.payments")
    assert float(loaded) == pytest.approx(csv, abs=0.01)
