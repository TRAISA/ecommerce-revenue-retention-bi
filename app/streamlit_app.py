"""MapleCart Revenue & Retention dashboard (interactive fallback for the Power BI report).

Reads only the small KPI CSVs in dashboards/powerbi/data/kpi, so it runs without a database.
The charts and numbers come from retention_bi.charts, the same module that builds the static
case study, so both always agree.

Run locally:  make dashboard   (or: uv run streamlit run app/streamlit_app.py)
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
# Lets the app run from a plain checkout (for example on Streamlit Community Cloud) without
# installing the package first. charts.py only needs pandas and plotly.
sys.path.insert(0, str(ROOT / "src"))

from retention_bi import charts  # noqa: E402

KPI_DIR = ROOT / "dashboards" / "powerbi" / "data" / "kpi"

st.set_page_config(page_title="MapleCart Revenue & Retention", page_icon="📈", layout="wide")


@st.cache_data
def load() -> tuple[charts.Kpis, charts.Headline]:
    kpis = charts.load_kpis(KPI_DIR)
    return kpis, charts.headline(kpis)


k, h = load()


def show(fig, where=st) -> None:
    where.plotly_chart(fig, use_container_width=True)


st.title("MapleCart Revenue & Retention")
st.caption(
    "Synthetic data for a portfolio project: MapleCart is a fictional Canadian online home store. "
    "Jan 2025 to Nov 2026, CAD. Revenue is net of cancellations and returns, "
    "before freight and tax."
)

overview, retention, operations = st.tabs(
    ["Executive Overview", "Customer Retention", "Operations"]
)

with overview:
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Net revenue", charts.money(h.revenue))
    c2.metric("Orders", f"{h.orders:,}")
    c3.metric("Average order value", f"${h.aov:,.2f}")
    c4.metric("Repeat customers", f"{h.repeat_customers_pct:.0f}%")
    c5.metric("Revenue growth", f"{h.growth:+.0%}", help="Jan to Nov 2026 vs Jan to Nov 2025")
    show(charts.revenue_trend(k, h))
    left, right = st.columns(2)
    show(charts.category_revenue(k, h), left)
    show(charts.outdoor_seasonality(k, h), right)

with retention:
    c1, c2, c3 = st.columns(3)
    c1.metric(
        "Repeat customers", f"{h.repeat_customers_pct:.1f}%", help="Customers with 2 or more orders"
    )
    c2.metric("Revenue from repeat customers", f"{h.repeat_revenue_pct:.1f}%")
    c3.metric(
        "Revenue per customer, repeat vs one-time",
        f"${h.revenue_per_repeat:,.0f} vs ${h.revenue_per_one_time:,.0f}",
    )
    show(charts.cohort_heatmap(k, h))
    show(charts.repeat_split(k, h))

with operations:
    c1, c2, c3 = st.columns(3)
    c1.metric("Delivered late", f"{h.late_pct:.1f}%")
    c2.metric("Review score, late vs on time", f"{h.late_score:.2f} vs {h.on_time_score:.2f}")
    c3.metric("Lighting return rate", f"{h.lighting_return_pct:.1f}%")
    left, right = st.columns(2)
    show(charts.delivery_by_province(k, h), left)
    show(charts.review_by_delivery(k, h), right)
    show(charts.returns_by_category(k, h))
