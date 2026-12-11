"""Headline numbers and charts shared by the Streamlit dashboard and the static case study.

Both read the KPI CSVs written by `make export`, so the dashboard, the case-study web page and
the PDF always show the same figures. Chart titles are computed from the data, so each headline
always matches its chart. Only pandas and plotly are imported here, so the dashboard can run
anywhere without the database stack.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

NAVY, TEAL, GOLD, CORAL, SLATE = "#1B3A57", "#2A9D8F", "#E9C46A", "#E76F51", "#8D99AE"
REMOTE = {"NL", "NT", "YT", "NU"}


@dataclass(frozen=True)
class Kpis:
    """The exported KPI tables."""

    monthly: pd.DataFrame
    cohorts: pd.DataFrame
    repeat: pd.DataFrame  # indexed by customer_type
    categories: pd.DataFrame
    category_monthly: pd.DataFrame
    provinces: pd.DataFrame
    reviews: pd.DataFrame  # indexed by delivery_status


def load_kpis(kpi_dir: Path) -> Kpis:
    """Read every KPI CSV from dashboards/powerbi/data/kpi."""

    def read(name: str, dates: tuple[str, ...] = ()) -> pd.DataFrame:
        return pd.read_csv(kpi_dir / f"{name}.csv", parse_dates=list(dates))

    return Kpis(
        monthly=read("monthly_kpis", ("month_start",)),
        cohorts=read("cohort_retention", ("cohort_month",)),
        repeat=read("repeat_customers").set_index("customer_type"),
        categories=read("category_performance"),
        category_monthly=read("category_monthly", ("month_start",)),
        provinces=read("delivery_by_province"),
        reviews=read("review_by_delivery").set_index("delivery_status"),
    )


@dataclass(frozen=True)
class Headline:
    """Every number quoted in titles, cards and the case study."""

    revenue: float
    orders: int
    aov: float
    gross_margin_pct: float
    growth: float  # Jan to Nov 2026 vs Jan to Nov 2025
    best_month: pd.Timestamp
    best_month_revenue: float
    top_category: str
    top_category_share: float
    outdoor_summer: float
    outdoor_winter: float
    repeat_customers_pct: float
    repeat_revenue_pct: float
    revenue_per_repeat: float
    revenue_per_one_time: float
    month1_retention_pct: float
    late_pct: float
    late_score: float
    on_time_score: float
    late_low_star_pct: float
    on_time_low_star_pct: float
    remote_days: float
    other_days: float
    remote_late_pct: float
    other_late_pct: float
    lighting_return_pct: float
    other_return_pct: float


def _weighted(df: pd.DataFrame, value: str, weight: str) -> float:
    return float((df[value] * df[weight]).sum() / df[weight].sum())


def _outdoor_share(k: Kpis) -> pd.DataFrame:
    share = k.category_monthly.pivot_table(
        index="month_start", columns="category", values="revenue", aggfunc="sum"
    )
    return (share["Outdoor"] / share.sum(axis=1)).rename("share").reset_index()


def headline(k: Kpis) -> Headline:
    """Compute every headline figure from the KPI tables."""
    m = k.monthly
    jan_nov = m[m["month_start"].dt.month <= 11]
    by_year = jan_nov.groupby(jan_nov["month_start"].dt.year)["revenue"].sum()
    best = m.loc[m["revenue"].idxmax()]
    cats = k.categories.set_index("category")
    outdoor = _outdoor_share(k)
    month = outdoor["month_start"].dt.month
    rep, one = k.repeat.loc["Repeat"], k.repeat.loc["One-time"]
    late, on_time = k.reviews.loc["Late"], k.reviews.loc["On time"]
    remote = k.provinces[k.provinces["province"].isin(REMOTE)]
    other = k.provinces[~k.provinces["province"].isin(REMOTE)]
    return Headline(
        revenue=float(m["revenue"].sum()),
        orders=int(m["orders"].sum()),
        aov=float(m["revenue"].sum() / m["orders"].sum()),
        gross_margin_pct=float(100 * m["gross_margin"].sum() / m["revenue"].sum()),
        growth=float(by_year.get(2026, 0) / by_year.get(2025, 1) - 1),
        best_month=best["month_start"],
        best_month_revenue=float(best["revenue"]),
        top_category=str(cats["revenue"].idxmax()),
        top_category_share=float(cats["revenue"].max() / cats["revenue"].sum()),
        outdoor_summer=float(outdoor.loc[month.isin([5, 6, 7]), "share"].mean()),
        outdoor_winter=float(outdoor.loc[month.isin([12, 1, 2]), "share"].mean()),
        repeat_customers_pct=float(rep["pct_of_customers"]),
        repeat_revenue_pct=float(rep["pct_of_revenue"]),
        revenue_per_repeat=float(rep["revenue_per_customer"]),
        revenue_per_one_time=float(one["revenue_per_customer"]),
        month1_retention_pct=float(
            k.cohorts.loc[k.cohorts["months_since_first"] == 1, "retention_pct"].mean()
        ),
        late_pct=float(100 * late["delivered_orders"] / k.reviews["delivered_orders"].sum()),
        late_score=float(late["avg_review_score"]),
        on_time_score=float(on_time["avg_review_score"]),
        late_low_star_pct=float(late["pct_reviews_1_or_2_stars"]),
        on_time_low_star_pct=float(on_time["pct_reviews_1_or_2_stars"]),
        remote_days=_weighted(remote, "avg_delivery_days", "delivered_orders"),
        other_days=_weighted(other, "avg_delivery_days", "delivered_orders"),
        remote_late_pct=_weighted(remote, "late_pct", "delivered_orders"),
        other_late_pct=_weighted(other, "late_pct", "delivered_orders"),
        lighting_return_pct=float(cats.loc["Lighting", "return_rate_pct"]),
        other_return_pct=float(cats.drop("Lighting")["return_rate_pct"].mean()),
    )


def money(x: float) -> str:
    """$3.50M for millions, $206,576 otherwise."""
    return f"${x / 1e6:.2f}M" if x >= 1e6 else f"${x:,.0f}"


def style(fig: go.Figure, height: int = 380) -> go.Figure:
    """Apply the portfolio look to a chart."""
    fig.update_layout(
        template="simple_white",
        height=height,
        margin=dict(l=10, r=10, t=60, b=10),
        title_font=dict(size=17, color=NAVY),
        font=dict(color="#333333"),
        legend_title_text="",
    )
    return fig


# --- Revenue ------------------------------------------------------------------------------


def revenue_trend(k: Kpis, h: Headline) -> go.Figure:
    fig = px.line(
        k.monthly, x="month_start", y="revenue", markers=True, color_discrete_sequence=[NAVY]
    )
    fig.update_layout(
        title=f"Revenue grew {h.growth:+.0%} year on year and peaks around Black Friday and "
        f"December (best month: {h.best_month:%b %Y}, {money(h.best_month_revenue)})",
        xaxis_title="",
        yaxis_title="Net revenue (CAD)",
        yaxis_tickprefix="$",
    )
    return style(fig)


def category_revenue(k: Kpis, h: Headline) -> go.Figure:
    cats = k.categories.sort_values("revenue")
    fig = px.bar(
        cats,
        x="revenue",
        y="category",
        orientation="h",
        color_discrete_sequence=[TEAL],
        text_auto=".3s",
    )
    fig.update_layout(
        title=f"{h.top_category} brings {h.top_category_share:.0%} of revenue",
        xaxis_title="Net revenue (CAD)",
        yaxis_title="",
        xaxis_tickprefix="$",
    )
    return style(fig)


def outdoor_seasonality(k: Kpis, h: Headline) -> go.Figure:
    fig = px.bar(_outdoor_share(k), x="month_start", y="share", color_discrete_sequence=[GOLD])
    fig.update_layout(
        title=f"Outdoor is {h.outdoor_summer:.0%} of revenue in May to July, "
        f"{h.outdoor_winter:.0%} in winter",
        xaxis_title="",
        yaxis_title="Outdoor share of revenue",
        yaxis_tickformat=".0%",
    )
    return style(fig)


# --- Retention ----------------------------------------------------------------------------


def cohort_heatmap(k: Kpis, h: Headline, height: int = 640) -> go.Figure:
    matrix = (
        k.cohorts[k.cohorts["months_since_first"] <= 12]
        .pivot_table(index="cohort_month", columns="months_since_first", values="retention_pct")
        .reindex(columns=range(13))
    )
    # A missing cell is 0% if that month has already happened (nobody came back), and blank if
    # it is still in the future for that cohort.
    last_month = k.monthly["month_start"].max()
    for cohort in matrix.index:
        for m in matrix.columns:
            if pd.isna(matrix.at[cohort, m]) and cohort + pd.DateOffset(months=m) <= last_month:
                matrix.at[cohort, m] = 0.0
    labels = matrix.map(lambda v: "" if pd.isna(v) else f"{v:.1f}".removesuffix(".0"))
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
        title=f"About 1 in {round(100 / h.month1_retention_pct)} new customers buy again the "
        f"month after their first order (cohort retention, %)",
        xaxis_title="Months since first order",
        yaxis_title="Cohort (first order month)",
        yaxis_autorange="reversed",
    )
    return style(fig, height=height)


def repeat_split(k: Kpis, h: Headline) -> go.Figure:
    split = k.repeat.reset_index().melt(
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
        title=f"{h.repeat_customers_pct:.0f}% of customers are repeat buyers and bring "
        f"{h.repeat_revenue_pct:.0f}% of revenue",
        xaxis_title="",
        yaxis_title="%",
    )
    return style(fig)


# --- Operations ---------------------------------------------------------------------------


def delivery_by_province(k: Kpis, h: Headline) -> go.Figure:
    prov = k.provinces.sort_values("avg_delivery_days").copy()
    prov["region"] = prov["province"].map(lambda p: "Remote" if p in REMOTE else "Other")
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
        title=f"Remote regions wait {h.remote_days / h.other_days:.0f}x longer for deliveries",
        xaxis_title="Average days from order to delivery",
        yaxis_title="",
        xaxis_range=[0, prov["avg_delivery_days"].max() * 1.15],  # room for the labels
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    return style(fig, height=460)


def review_by_delivery(k: Kpis, h: Headline) -> go.Figure:
    fig = px.bar(
        k.reviews.reset_index(),
        x="delivery_status",
        y="avg_review_score",
        color="delivery_status",
        color_discrete_map={"Late": CORAL, "On time": TEAL},
        text_auto=".2f",
    )
    fig.update_layout(
        title=f"Late deliveries cost {h.on_time_score - h.late_score:.1f} stars: "
        f"{h.late_low_star_pct:.0f}% of their reviews are 1 or 2 stars",
        xaxis_title="",
        yaxis_title="Average review score (1 to 5)",
        showlegend=False,
        yaxis_range=[0, 5],
    )
    return style(fig, height=460)


def returns_by_category(k: Kpis, h: Headline) -> go.Figure:
    cats = k.categories.sort_values("return_rate_pct").copy()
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
        title=f"Lighting is returned {h.lighting_return_pct / h.other_return_pct:.0f}x as often "
        f"as other categories",
        xaxis_title="Return rate (% of delivered order lines)",
        yaxis_title="",
        showlegend=False,
        xaxis_range=[0, cats["return_rate_pct"].max() * 1.12],  # room for the labels
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    return style(fig)
