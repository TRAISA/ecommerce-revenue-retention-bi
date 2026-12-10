"""Tests for the mock data generator: reproducibility, internal consistency, injected patterns."""

from __future__ import annotations

import pandas as pd
import pytest

from retention_bi.generate import END, START, generate

SMALL = 0.05  # about 600 customers: fast enough for every test run


@pytest.fixture(scope="module")
def tables() -> dict[str, pd.DataFrame]:
    return generate(seed=7, scale=SMALL)


@pytest.fixture(scope="module")
def larger() -> dict[str, pd.DataFrame]:
    """Big enough for pattern checks to be stable."""
    return generate(seed=42, scale=0.3)


def test_same_seed_gives_identical_data(tables):
    again = generate(seed=7, scale=SMALL)
    for name, df in tables.items():
        pd.testing.assert_frame_equal(df, again[name], obj=name)


def test_different_seed_gives_different_data(tables):
    other = generate(seed=8, scale=SMALL)
    assert not tables["orders"].equals(other["orders"])


def test_scale_controls_volume():
    small, double = generate(seed=1, scale=0.05), generate(seed=1, scale=0.1)
    ratio = len(double["orders"]) / len(small["orders"])
    assert 1.7 < ratio < 2.3


def test_keys_are_unique(tables):
    assert tables["customers"]["customer_id"].is_unique
    assert tables["orders"]["order_id"].is_unique
    assert not tables["order_items"].duplicated(["order_id", "line_no"]).any()
    assert not tables["payments"].duplicated(["order_id", "payment_seq"]).any()


def test_foreign_keys_resolve(tables):
    t = tables
    assert t["orders"]["customer_id"].isin(t["customers"]["customer_id"]).all()
    assert t["order_items"]["order_id"].isin(t["orders"]["order_id"]).all()
    assert t["order_items"]["product_id"].isin(t["products"]["product_id"]).all()
    assert t["products"]["seller_id"].isin(t["sellers"]["seller_id"]).all()
    assert t["payments"]["order_id"].isin(t["orders"]["order_id"]).all()
    assert t["reviews"]["order_id"].isin(t["orders"]["order_id"]).all()


def test_orders_fall_inside_the_data_period(tables):
    ts = pd.to_datetime(tables["orders"]["order_purchase_ts"])
    assert ts.min() >= START
    assert ts.max() < END + pd.Timedelta(days=1)


def test_payments_match_items_plus_freight(tables):
    items = tables["order_items"]
    due = (
        (items["quantity"] * items["unit_price"] + items["freight_value"])
        .groupby(items["order_id"])
        .sum()
    )
    paid = tables["payments"].groupby("order_id")["payment_value"].sum()
    diff = (due.loc[paid.index] - paid).abs()
    assert (diff < 0.011).all()


def test_cancelled_orders_have_no_payment_delivery_or_review(tables):
    orders = tables["orders"]
    cancelled = orders.loc[orders["order_status"] == "cancelled", "order_id"]
    assert not tables["payments"]["order_id"].isin(cancelled).any()
    assert not tables["reviews"]["order_id"].isin(cancelled).any()
    assert orders.loc[orders["order_status"] == "cancelled", "delivered_date"].isna().all()


def test_duplicate_accounts_share_an_email(tables):
    emails = tables["customers"]["email"].str.strip().str.lower()
    assert emails.duplicated().sum() > 0  # injected data-quality issue


def test_lighting_returns_far_more_than_other_categories(larger):
    items = larger["order_items"].merge(larger["products"][["product_id", "category"]])
    delivered = larger["orders"].loc[larger["orders"]["order_status"] == "delivered", "order_id"]
    rate = items[items["order_id"].isin(delivered)].groupby("category")["is_returned"].mean()
    assert rate["Lighting"] > 2.5 * rate.drop("Lighting").mean()


def test_remote_deliveries_are_slower(larger):
    orders = larger["orders"].merge(larger["customers"][["customer_id", "province"]])
    done = orders[orders["order_status"] == "delivered"]
    days = (
        pd.to_datetime(done["delivered_date"])
        - pd.to_datetime(done["order_purchase_ts"]).dt.normalize()
    ).dt.days
    remote = done["province"].isin(["NL", "NT", "YT", "NU"])
    assert days[remote].mean() > 2 * days[~remote].mean()
