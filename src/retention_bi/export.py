"""Export the warehouse to CSV for Power BI and the Streamlit dashboard.

    dashboards/powerbi/data/star/  the star schema (dimensions and facts) for the Power BI model
    dashboards/powerbi/data/kpi/   the KPI views, used by Streamlit and by the cohort heatmap

The column lists below are the contract with the Power BI model: change them together.
Every query has a full ORDER BY, so re-exporting the same data gives byte-identical files.

Usage:
    python -m retention_bi.export
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from retention_bi.config import EXPORT_DIR
from retention_bi.db import engine

STAR_TABLES = {
    "dim_date": "SELECT * FROM marts.dim_date ORDER BY date_key",
    "dim_product_category": "SELECT * FROM marts.dim_product_category ORDER BY category_key",
    "dim_seller": (
        "SELECT seller_key, seller_name, province FROM marts.dim_seller ORDER BY seller_key"
    ),
    "dim_product": (
        "SELECT product_key, sku, product_name, category_key, seller_key, list_price, unit_cost "
        "FROM marts.dim_product ORDER BY product_key"
    ),
    "dim_payment_type": (
        "SELECT payment_type_key, payment_type_name FROM marts.dim_payment_type "
        "ORDER BY payment_type_key"
    ),
    # customer_unique_id is a hash only needed inside the warehouse, so it stays out.
    "dim_customer": (
        "SELECT customer_key, city, province, account_count, first_order_date, cohort_month "
        "FROM marts.dim_customer ORDER BY customer_key"
    ),
    "fact_orders": (
        "SELECT order_id, customer_key, order_date_key, order_purchase_ts, order_status, "
        "payment_type_key, line_count, units, items_amount, freight_amount, payment_total, "
        "net_revenue, net_cost, has_return, estimated_delivery_date, delivered_date, "
        "delivery_days, is_late, review_score, customer_order_number FROM marts.fact_orders "
        "ORDER BY order_id"
    ),
    "fact_order_items": (
        "SELECT order_id, line_no, order_date_key, customer_key, product_key, seller_key, "
        "quantity, unit_price, line_amount, freight_value, is_returned, is_cancelled, "
        "net_revenue, net_cost FROM marts.fact_order_items ORDER BY order_id, line_no"
    ),
}

KPI_VIEWS = {
    "monthly_kpis": "SELECT * FROM analytics.v_monthly_kpis ORDER BY month_start",
    "cohort_retention": (
        "SELECT * FROM analytics.v_cohort_retention ORDER BY cohort_month, months_since_first"
    ),
    "repeat_customers": "SELECT * FROM analytics.v_repeat_customers ORDER BY customer_type",
    "category_performance": (
        "SELECT * FROM analytics.v_category_performance ORDER BY revenue DESC, category"
    ),
    "category_monthly": (
        "SELECT * FROM analytics.v_category_monthly ORDER BY month_start, category"
    ),
    "delivery_by_province": (
        "SELECT * FROM analytics.v_delivery_by_province ORDER BY avg_delivery_days DESC, province"
    ),
    "review_by_delivery": "SELECT * FROM analytics.v_review_by_delivery ORDER BY delivery_status",
}


# Integer columns that can be NULL. pandas would otherwise write them as 3.0, and Power BI would
# then type the key as decimal and refuse to relate it to the whole-number dimension key.
NULLABLE_INT_COLUMNS = {
    "payment_type_key",
    "delivery_days",
    "review_score",
    "customer_order_number",
}


def _tidy(df: pd.DataFrame) -> pd.DataFrame:
    for col in NULLABLE_INT_COLUMNS & set(df.columns):
        if df[col].dropna().map(float).map(float.is_integer).all():
            df[col] = df[col].astype("Int64")
    return df


def export_all(database: str | None = None, out_dir: Path = EXPORT_DIR) -> dict[str, int]:
    """Write every star table and KPI view to CSV. Returns rows written per file."""
    eng = engine(database)
    written = {}
    for folder, queries in (("star", STAR_TABLES), ("kpi", KPI_VIEWS)):
        out = out_dir / folder
        out.mkdir(parents=True, exist_ok=True)
        for name, sql in queries.items():
            df = _tidy(pd.read_sql(sql, eng, coerce_float=True))
            # Money and percentages are written with exactly 2 decimals.
            df.to_csv(out / f"{name}.csv", index=False, lineterminator="\n", float_format="%.2f")
            written[f"{folder}/{name}"] = len(df)
    return written


def main() -> None:
    for name, rows in export_all().items():
        print(f"{name:<28} {rows:>7,} rows")
    print(f"written to {EXPORT_DIR}")


if __name__ == "__main__":
    main()
