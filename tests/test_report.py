"""The public case study: every chart present, numbers taken from the data, safe for print."""

from __future__ import annotations

import re

import pytest

from retention_bi import charts
from retention_bi.config import EXPORT_DIR
from retention_bi.report import MOBILE_JS, PDF_NAME, REPO_URL, SITE_DIR, _wrap_title, build_html

CHART_NAMES = ["trend", "category", "outdoor", "cohort", "repeat", "province", "reviews", "returns"]


@pytest.fixture(scope="module")
def web() -> str:
    return build_html()


@pytest.fixture(scope="module")
def printable() -> str:
    return build_html(for_print=True)


@pytest.fixture(scope="module")
def headline() -> charts.Headline:
    return charts.headline(charts.load_kpis(EXPORT_DIR / "kpi"))


def test_every_chart_is_on_the_page(web):
    for name in CHART_NAMES:
        assert f'id="chart-{name}"' in web


def test_no_template_placeholders_left(web, printable):
    for page in (web, printable):
        assert not re.search(r"\$[a-z_]+", page.split("<script")[0])


def test_headline_numbers_come_from_the_data(web, headline):
    assert charts.money(headline.revenue) in web
    assert f"{headline.orders:,}" in web
    assert f"{headline.repeat_revenue_pct:.0f}%" in web


def test_page_carries_data_notice_and_links(web):
    assert "Data notice" in web and "fictional company" in web
    assert REPO_URL in web
    assert f'href="{PDF_NAME}"' in web


def test_print_version_needs_no_network_and_no_mobile_script(printable):
    assert '<script src="https://cdn.plot.ly' not in printable  # plotly.js is inlined
    assert MOBILE_JS not in printable


def test_web_version_loads_plotly_from_cdn(web):
    assert re.search(r"https://cdn\.plot\.ly/plotly-[\d.]+\.min\.js", web)


def test_committed_page_matches_the_data():
    """site/index.html must be rebuilt (make report) whenever the data or charts change."""
    assert (SITE_DIR / "index.html").read_text(encoding="utf-8") == build_html()


@pytest.mark.parametrize(
    ("text", "limit", "expected"),
    [
        ("short title", 80, "short title"),
        ("one two three four", 9, "one two<br>three four"),
    ],
)
def test_wrap_title(text, limit, expected):
    assert _wrap_title(text, limit) == expected
