"""Data-quality checks on the warehouse built from data/sample.

These are the checks a BI team runs before trusting a dashboard: nothing lost between layers,
keys complete, money reconciles to the cent, and each cleaning rule did what it says.
"""

from __future__ import annotations

import pytest

from tests.helpers import scalar

pytestmark = pytest.mark.db

MART_KEYS = {
    "dim_date": "date_key",
    "dim_product_category": "category_key",
    "dim_seller": "seller_key",
    "dim_product": "product_key",
    "dim_payment_type": "payment_type_key",
    "dim_customer": "customer_key",
    "fact_orders": "order_id",
}

FACT_FOREIGN_KEYS = {
    "fact_orders": ["customer_key", "order_date_key"],
    "fact_order_items": ["order_id", "customer_key", "product_key", "seller_key", "order_date_key"],
}


# --- Completeness: nothing is lost or duplicated between staging and the marts ---------------


def test_every_order_reaches_fact_orders(db):
    assert scalar(db, "SELECT COUNT(*) FROM marts.fact_orders") == scalar(
        db, "SELECT COUNT(*) FROM staging.orders"
    )


def test_every_priced_line_reaches_fact_order_items(db):
    expected = scalar(db, "SELECT COUNT(*) FROM staging.order_items WHERE unit_price > 0")
    assert scalar(db, "SELECT COUNT(*) FROM marts.fact_order_items") == expected


@pytest.mark.parametrize(("table", "key"), MART_KEYS.items())
def test_mart_keys_are_unique_and_not_null(db, table, key):
    total, distinct, nulls = db.execute(
        f"SELECT COUNT(*), COUNT(DISTINCT {key}), COUNT(*) - COUNT({key}) FROM marts.{table}"
    ).fetchone()
    assert nulls == 0
    assert distinct == total


@pytest.mark.parametrize(
    ("table", "column"), [(t, c) for t, cols in FACT_FOREIGN_KEYS.items() for c in cols]
)
def test_fact_foreign_keys_are_never_null(db, table, column):
    assert scalar(db, f"SELECT COUNT(*) FROM marts.{table} WHERE {column} IS NULL") == 0


def test_dim_date_covers_every_date_used(db):
    missing = scalar(
        db,
        """
        SELECT COUNT(*) FROM (
            SELECT order_purchase_ts::DATE AS d FROM marts.fact_orders
            UNION SELECT delivered_date FROM marts.fact_orders WHERE delivered_date IS NOT NULL
            UNION SELECT estimated_delivery_date FROM marts.fact_orders
        ) AS used
        WHERE d NOT IN (SELECT full_date FROM marts.dim_date)
        """,
    )
    assert missing == 0


# --- Money reconciles ----------------------------------------------------------------------


def test_order_revenue_equals_sum_of_its_lines(db):
    mismatches = scalar(
        db,
        """
        SELECT COUNT(*) FROM marts.fact_orders AS o
        JOIN (SELECT order_id, SUM(net_revenue) AS rev, SUM(line_amount) AS amt
              FROM marts.fact_order_items GROUP BY order_id) AS l USING (order_id)
        WHERE ABS(o.net_revenue - l.rev) > 0.01 OR ABS(o.items_amount - l.amt) > 0.01
        """,
    )
    assert mismatches == 0


def test_payments_equal_items_plus_freight(db):
    mismatches = scalar(
        db,
        """
        SELECT COUNT(*) FROM marts.fact_orders
        WHERE order_status <> 'cancelled'
          AND ABS(payment_total - (items_amount + freight_amount)) > 0.01
        """,
    )
    assert mismatches == 0


def test_cancelled_orders_carry_no_revenue_or_payment(db):
    leaked = scalar(
        db,
        """
        SELECT COUNT(*) FROM marts.fact_orders
        WHERE order_status = 'cancelled' AND (net_revenue <> 0 OR payment_total <> 0)
        """,
    )
    assert leaked == 0


def test_returned_lines_carry_no_net_revenue(db):
    assert (
        scalar(
            db, "SELECT COUNT(*) FROM marts.fact_order_items WHERE is_returned AND net_revenue <> 0"
        )
        == 0
    )


def test_monthly_kpis_add_up_to_the_fact_table(db):
    kpi_total = scalar(db, "SELECT SUM(revenue) FROM analytics.v_monthly_kpis")
    fact_total = scalar(db, "SELECT SUM(net_revenue) FROM marts.fact_orders")
    assert kpi_total == fact_total


# --- Cleaning rules did their job ----------------------------------------------------------


def test_duplicate_accounts_collapse_to_one_customer(db):
    people = scalar(db, "SELECT COUNT(DISTINCT LOWER(TRIM(email))) FROM staging.customers")
    accounts = scalar(db, "SELECT COUNT(*) FROM staging.customers")
    assert accounts > people  # the sample really contains duplicates
    assert scalar(db, "SELECT COUNT(*) FROM marts.dim_customer") == people


def test_marts_hold_no_personal_data(db):
    pii = scalar(
        db,
        """
        SELECT COUNT(*) FROM information_schema.columns
        WHERE table_schema = 'marts' AND column_name IN ('email', 'first_name', 'last_name')
        """,
    )
    assert pii == 0


def test_zero_price_lines_are_excluded(db):
    assert scalar(db, "SELECT COUNT(*) FROM staging.order_items WHERE unit_price = 0") > 0
    assert scalar(db, "SELECT COUNT(*) FROM marts.fact_order_items WHERE unit_price <= 0") == 0


def test_late_flag_only_set_for_delivered_orders(db):
    wrong = scalar(
        db,
        """
        SELECT COUNT(*) FROM marts.fact_orders
        WHERE (delivered_date IS NULL) <> (is_late IS NULL)
        """,
    )
    assert wrong == 0


def test_review_scores_are_between_1_and_5(db):
    assert (
        scalar(db, "SELECT COUNT(*) FROM marts.fact_orders WHERE review_score NOT BETWEEN 1 AND 5")
        == 0
    )


# --- KPI views behave --------------------------------------------------------------------


def test_every_cohort_starts_at_100_percent(db):
    assert (
        scalar(
            db,
            "SELECT COUNT(*) FROM analytics.v_cohort_retention "
            "WHERE months_since_first = 0 AND retention_pct <> 100",
        )
        == 0
    )


def test_repeat_and_one_time_customers_cover_everyone(db):
    pct_customers, pct_revenue = db.execute(
        "SELECT SUM(pct_of_customers), SUM(pct_of_revenue) FROM analytics.v_repeat_customers"
    ).fetchone()
    assert float(pct_customers) == pytest.approx(100, abs=0.2)
    assert float(pct_revenue) == pytest.approx(100, abs=0.2)


def test_customer_order_numbers_start_at_1(db):
    bad = scalar(
        db,
        """
        SELECT COUNT(*) FROM (
            SELECT customer_key, MIN(customer_order_number) AS first_no
            FROM marts.fact_orders WHERE customer_order_number IS NOT NULL
            GROUP BY customer_key
        ) AS firsts WHERE first_no <> 1
        """,
    )
    assert bad == 0
