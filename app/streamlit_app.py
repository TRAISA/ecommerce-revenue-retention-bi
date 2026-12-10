"""MapleCart Revenue & Retention dashboard (Streamlit fallback for the Power BI report).

Reads only the small KPI CSVs in dashboards/powerbi/data/kpi, so it runs without a database and
can be hosted on Streamlit Community Cloud. Chart titles are computed from the data, so the
headline always matches the numbers underneath it.

Run locally:  make dashboard   (or: uv run streamlit run app/streamlit_app.py)
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

KPI_DIR = Path(__file__).resolve().parents[1] / "dashboards" / "powerbi" / "data" / "kpi"

NAVY, TEAL, GOLD, CORAL, SLATE = "#1B3A57", "#2A9D8F", "#E9C46A", "#E76F51", "#8D99AE"
REMOTE = {"NL", "NT", "YT", "NU"}

st.set_page_config(page_title="MapleCart Revenue & Retention", page_icon="📈", layout="wide")


@st.cache_data
def load(name: str, dates: tuple[str, ...] = ()) -> pd.DataFrame:
    return pd.read_csv(KPI_DIR / f"{name}.csv", parse_dates=list(dates))


def style(fig: go.Figure, height: int = 380) -> go.Figure:
    fig.update_layout(
        template="simple_white",
        height=height,
        margin=dict(l=10, r=10, t=60, b=10),
        title_font=dict(size=17, color=NAVY),
        font=dict(color="#333333"),
        legend_title_text="",
    )
    return fig


def money(x: float) -> str:
    return f"${x / 1e6:.2f}M" if x >= 1e6 else f"${x:,.0f}"


monthly = load("monthly_kpis", ("month_start",))
cohorts = load("cohort_retention", ("cohort_month",))
repeat = load("repeat_customers").set_index("customer_type")
categories = load("category_performance")
category_monthly = load("category_monthly", ("month_start",))
provinces = load("delivery_by_province")
reviews = load("review_by_delivery").set_index("delivery_status")

st.title("MapleCart Revenue & Retention")
st.caption(
    "Synthetic data for a portfolio project: MapleCart is a fictional Canadian online home store. "
    "Jan 2025 to Nov 2026, CAD. Revenue is net of cancellations and returns, "
    "before freight and tax."
)

overview, retention, operations = st.tabs(
    ["Executive Overview", "Customer Retention", "Operations"]
)

# --- Executive Overview -------------------------------------------------------------------
with overview:
    revenue, orders = monthly["revenue"].sum(), monthly["orders"].sum()
    jan_nov = monthly[monthly["month_start"].dt.month <= 11]
    by_year = jan_nov.groupby(jan_nov["month_start"].dt.year)["revenue"].sum()
    growth = by_year.get(2026, 0) / by_year.get(2025, 1) - 1

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Net revenue", money(revenue))
    c2.metric("Orders", f"{orders:,}")
    c3.metric("Average order value", f"${revenue / orders:,.2f}")
    c4.metric("Repeat customers", f"{repeat.loc['Repeat', 'pct_of_customers']:.0f}%")
    c5.metric("Revenue growth", f"{growth:+.0%}", help="Jan to Nov 2026 vs Jan to Nov 2025")

    peak = monthly.loc[monthly["revenue"].idxmax()]
    fig = px.line(
        monthly, x="month_start", y="revenue", markers=True, color_discrete_sequence=[NAVY]
    )
    fig.update_layout(
        title=f"Revenue grew {growth:+.0%} year on year and peaks around Black Friday and "
        f"December (best month: {peak['month_start']:%b %Y}, {money(peak['revenue'])})",
        xaxis_title="",
        yaxis_title="Net revenue (CAD)",
        yaxis_tickprefix="$",
    )
    st.plotly_chart(style(fig), use_container_width=True)

    left, right = st.columns(2)
    cats = categories.sort_values("revenue")
    top = cats.iloc[-1]
    fig = px.bar(
        cats,
        x="revenue",
        y="category",
        orientation="h",
        color_discrete_sequence=[TEAL],
        text_auto=".3s",
    )
    fig.update_layout(
        title=f"{top['category']} brings {top['revenue'] / cats['revenue'].sum():.0%} of revenue",
        xaxis_title="Net revenue (CAD)",
        yaxis_title="",
        xaxis_tickprefix="$",
    )
    left.plotly_chart(style(fig), use_container_width=True)

    share = category_monthly.pivot_table(
        index="month_start", columns="category", values="revenue", aggfunc="sum"
    )
    outdoor_share = (share["Outdoor"] / share.sum(axis=1)).rename("share").reset_index()
    summer = outdoor_share[outdoor_share["month_start"].dt.month.isin([5, 6, 7])]["share"].mean()
    winter = outdoor_share[outdoor_share["month_start"].dt.month.isin([12, 1, 2])]["share"].mean()
    fig = px.bar(outdoor_share, x="month_start", y="share", color_discrete_sequence=[GOLD])
    fig.update_layout(
        title=f"Outdoor is {summer:.0%} of revenue in May to July, {winter:.0%} in winter",
        xaxis_title="",
        yaxis_title="Outdoor share of revenue",
        yaxis_tickformat=".0%",
    )
    right.plotly_chart(style(fig), use_container_width=True)

# --- Customer Retention -------------------------------------------------------------------
with retention:
    rep, one = repeat.loc["Repeat"], repeat.loc["One-time"]
    c1, c2, c3 = st.columns(3)
    c1.metric(
        "Repeat customers",
        f"{rep['pct_of_customers']:.1f}%",
        help="Customers with 2 or more orders",
    )
    c2.metric("Revenue from repeat customers", f"{rep['pct_of_revenue']:.1f}%")
    c3.metric(
        "Revenue per customer, repeat vs one-time",
        f"${rep['revenue_per_customer']:,.0f} vs ${one['revenue_per_customer']:,.0f}",
    )

    matrix = (
        cohorts[cohorts["months_since_first"] <= 12]
        .pivot_table(index="cohort_month", columns="months_since_first", values="retention_pct")
        .reindex(columns=range(13))
    )
    # A missing cell is 0% if that month has already happened (nobody came back), and blank if
    # it is still in the future for that cohort.
    last_month = monthly["month_start"].max()
    for cohort in matrix.index:
        for m in matrix.columns:
            if pd.isna(matrix.at[cohort, m]) and cohort + pd.DateOffset(months=m) <= last_month:
                matrix.at[cohort, m] = 0.0
    labels = matrix.map(lambda v: "" if pd.isna(v) else f"{v:.1f}".removesuffix(".0"))
    month1 = cohorts.loc[cohorts["months_since_first"] == 1, "retention_pct"].mean()
    fig = go.Figure(
        go.Heatmap(
            z=matrix.values,
            x=[str(c) for c in matrix.columns],
            y=[f"{d:%b %Y}" for d in matrix.index],
            colorscale=[[0, "#FFFFFF"], [0.1, "#9FD3CD"], [1, NAVY]],
            zmin=0,
            zmax=20,
            text=labels.values,
            texttemplate="%{text}",
            hovertemplate="Cohort %{y}, month %{x}: %{z:.1f}% active<extra></extra>",
            colorbar=dict(title="% active"),
        )
    )
    fig.update_layout(
        title=f"About 1 in {round(100 / month1)} new customers buy again the month after their "
        f"first order (cohort retention, %)",
        xaxis_title="Months since first order",
        yaxis_title="Cohort (first order month)",
        yaxis_autorange="reversed",
    )
    st.plotly_chart(style(fig, height=640), use_container_width=True)

    split = repeat.reset_index().melt(
        id_vars="customer_type",
        value_vars=["pct_of_customers", "pct_of_revenue"],
        var_name="measure",
        value_name="pct",
    )
    split["measure"] = split["measure"].map(
        {"pct_of_customers": "Share of customers", "pct_of_revenue": "Share of revenue"}
    )
    fig = px.bar(
        split,
        x="measure",
        y="pct",
        color="customer_type",
        barmode="group",
        text_auto=".0f",
        color_discrete_map={"Repeat": TEAL, "One-time": SLATE},
    )
    fig.update_layout(
        title=f"{rep['pct_of_customers']:.0f}% of customers are repeat buyers and bring "
        f"{rep['pct_of_revenue']:.0f}% of revenue",
        xaxis_title="",
        yaxis_title="%",
    )
    st.plotly_chart(style(fig), use_container_width=True)

# --- Operations ---------------------------------------------------------------------------
with operations:
    late, on_time = reviews.loc["Late"], reviews.loc["On time"]
    total_delivered = reviews["delivered_orders"].sum()
    c1, c2, c3 = st.columns(3)
    c1.metric("Delivered late", f"{late['delivered_orders'] / total_delivered:.1%}")
    c2.metric(
        "Review score, late vs on time",
        f"{late['avg_review_score']:.2f} vs {on_time['avg_review_score']:.2f}",
    )
    lighting = categories.set_index("category").loc["Lighting", "return_rate_pct"]
    c3.metric("Lighting return rate", f"{lighting:.1f}%")

    left, right = st.columns(2)
    prov = provinces.sort_values("avg_delivery_days")
    prov["region"] = prov["province"].map(lambda p: "Remote" if p in REMOTE else "Other")
    remote_days = prov[prov["region"] == "Remote"]["avg_delivery_days"].mean()
    other_days = (
        prov[prov["region"] == "Other"]["avg_delivery_days"]
        * prov[prov["region"] == "Other"]["delivered_orders"]
    ).sum() / prov[prov["region"] == "Other"]["delivered_orders"].sum()
    fig = px.bar(
        prov,
        x="avg_delivery_days",
        y="province",
        orientation="h",
        color="region",
        color_discrete_map={"Remote": CORAL, "Other": NAVY},
        text_auto=".1f",
    )
    fig.update_layout(
        title=f"Remote regions wait {remote_days / other_days:.0f}x longer for deliveries",
        xaxis_title="Average days from order to delivery",
        yaxis_title="",
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    left.plotly_chart(style(fig, height=460), use_container_width=True)

    gap = on_time["avg_review_score"] - late["avg_review_score"]
    rv = reviews.reset_index()
    fig = px.bar(
        rv,
        x="delivery_status",
        y="avg_review_score",
        color="delivery_status",
        color_discrete_map={"Late": CORAL, "On time": TEAL},
        text_auto=".2f",
    )
    fig.update_layout(
        title=f"Late deliveries cost {gap:.1f} stars: {late['pct_reviews_1_or_2_stars']:.0f}% "
        f"of their reviews are 1 or 2 stars",
        xaxis_title="",
        yaxis_title="Average review score (1 to 5)",
        showlegend=False,
        yaxis_range=[0, 5],
    )
    right.plotly_chart(style(fig, height=460), use_container_width=True)

    cats = categories.sort_values("return_rate_pct")
    others = cats[cats["category"] != "Lighting"]["return_rate_pct"].mean()
    cats["highlight"] = cats["category"].map(lambda c: "Lighting" if c == "Lighting" else "Other")
    fig = px.bar(
        cats,
        x="return_rate_pct",
        y="category",
        orientation="h",
        color="highlight",
        color_discrete_map={"Lighting": CORAL, "Other": SLATE},
        text_auto=".1f",
    )
    fig.update_layout(
        title=f"Lighting is returned {lighting / others:.0f}x as often as other categories",
        xaxis_title="Return rate (% of delivered order lines)",
        yaxis_title="",
        showlegend=False,
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    st.plotly_chart(style(fig), use_container_width=True)
