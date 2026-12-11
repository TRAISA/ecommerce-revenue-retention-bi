"""Build the public case study: a static web page and a PDF, from the exported KPI tables.

    site/index.html                                   interactive page, ready for any static host
    site/maplecart-revenue-retention-case-study.pdf   the same content laid out for print

The web page loads plotly.js from its CDN. The PDF is printed by headless Chrome or Edge from a
print version with plotly.js inlined, so printing needs no network. Set CHROME_PATH if the
browser is not in a standard location.

Usage:
    python -m retention_bi.report            # web page and PDF
    python -m retention_bi.report --no-pdf   # web page only
"""

from __future__ import annotations

import argparse
import html
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from string import Template

import pandas as pd
import plotly.offline
from plotly.graph_objects import Figure

from retention_bi import charts
from retention_bi.config import EXPORT_DIR, PROJECT_ROOT

SITE_DIR = PROJECT_ROOT / "site"
PDF_NAME = "maplecart-revenue-retention-case-study.pdf"
REPO_URL = "https://github.com/TRAISA/ecommerce-revenue-retention-bi"
LINKEDIN_URL = "https://www.linkedin.com/in/raisatariktapti/"
GITHUB_URL = "https://github.com/TRAISA"
PRINT_WIDTH = 700  # px: a US Letter page minus margins
PAGE = Template((Path(__file__).parent / "templates" / "case_study.html").read_text("utf-8"))

BROWSER_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "google-chrome",
    "chromium",
    "chromium-browser",
    "microsoft-edge",
]


# Shorter charts in print, so a heading, its text and up to three charts fit on one page.
PRINT_HEIGHTS = {"cohort": 520, "province": 330}
PRINT_DEFAULT_HEIGHT = 215
TITLE_CHARS_PER_LINE = 80  # at 14 px in a 700 px chart
HALF_WIDTH_CHARTS = {"category", "outdoor", "province", "reviews"}  # side by side on the web
HALF_WIDTH_TITLE_CHARS = 50


def _wrap_title(text: str, limit: int = TITLE_CHARS_PER_LINE) -> str:
    """Break a long chart title onto two lines at the last space before the limit."""
    if len(text) <= limit:
        return text
    cut = text.rfind(" ", 0, limit)
    return text[:cut] + "<br>" + text[cut + 1 :]


def _figures(k: charts.Kpis, h: charts.Headline, for_print: bool) -> dict[str, Figure]:
    figs = {
        "trend": charts.revenue_trend(k, h),
        "category": charts.category_revenue(k, h),
        "outdoor": charts.outdoor_seasonality(k, h),
        "cohort": charts.cohort_heatmap(k, h),
        "repeat": charts.repeat_split(k, h),
        "province": charts.delivery_by_province(k, h),
        "reviews": charts.review_by_delivery(k, h),
        "returns": charts.returns_by_category(k, h),
    }
    if not for_print:
        for name in HALF_WIDTH_CHARTS:
            wrapped = _wrap_title(figs[name].layout.title.text, HALF_WIDTH_TITLE_CHARS)
            if "<br>" in wrapped:
                figs[name].update_layout(title_text=wrapped, margin_t=85)
    if for_print:
        for name, fig in figs.items():
            wrapped = _wrap_title(fig.layout.title.text)
            fig.update_layout(
                width=PRINT_WIDTH,
                height=PRINT_HEIGHTS.get(name, PRINT_DEFAULT_HEIGHT),
                title_text=wrapped,
                title_font_size=14,
                margin_t=75 if "<br>" in wrapped else 50,
            )
    return figs


# On phones, chart titles written for a desktop width would be cut off, so the web page re-wraps
# them to fit the screen. Not used for the PDF, which has a fixed page width.
MOBILE_JS = """<script>
window.addEventListener("load", function () {
  var maxChars = Math.max(24, Math.floor(window.innerWidth / 9.5));
  if (window.innerWidth >= 760) return;
  document.querySelectorAll(".js-plotly-plot").forEach(function (div) {
    var title = (div.layout && div.layout.title && div.layout.title.text) || "";
    var words = title.replace(/<br>/g, " ").split(" "), lines = [], line = "";
    words.forEach(function (w) {
      if ((line + " " + w).trim().length > maxChars) { lines.push(line.trim()); line = w; }
      else { line += " " + w; }
    });
    lines.push(line.trim());
    Plotly.relayout(div, {"title.text": lines.join("<br>"), "title.font.size": 14,
                          "margin.t": 24 + 20 * lines.length});
  });
});
</script>"""


def _chart_html(name: str, fig: Figure, for_print: bool) -> str:
    config = {"staticPlot": True} if for_print else {"displayModeBar": False, "responsive": True}
    # A fixed div id keeps the generated page identical from build to build.
    body = fig.to_html(
        full_html=False, include_plotlyjs=False, div_id=f"chart-{name}", config=config
    )
    return f'<div class="chart">{body}</div>'


def _model_counts() -> dict[str, int]:
    star = EXPORT_DIR / "star"
    customers = pd.read_csv(star / "dim_customer.csv", usecols=["account_count"])
    return {
        "lines": len(pd.read_csv(star / "fact_order_items.csv", usecols=["order_id"])),
        "orders_all": len(pd.read_csv(star / "fact_orders.csv", usecols=["order_id"])),
        "customers": len(customers),
        "accounts": int(customers["account_count"].sum()),
    }


def build_html(kpi_dir: Path = EXPORT_DIR / "kpi", for_print: bool = False) -> str:
    """Render the case study as one HTML document."""
    k = charts.load_kpis(kpi_dir)
    h = charts.headline(k)
    counts = _model_counts()
    figs = {
        name: _chart_html(name, fig, for_print) for name, fig in _figures(k, h, for_print).items()
    }
    if for_print:
        plotly_js = f'<script type="text/javascript">{plotly.offline.get_plotlyjs()}</script>'
    else:
        version = plotly.offline.get_plotlyjs_version()
        plotly_js = (
            f'<script src="https://cdn.plot.ly/plotly-{version}.min.js" charset="utf-8"></script>'
        )

    values = {
        "plotly_js": plotly_js,
        "pdf_name": PDF_NAME,
        "repo_url": REPO_URL,
        "linkedin_url": LINKEDIN_URL,
        "github_url": GITHUB_URL,
        "revenue": charts.money(h.revenue),
        "orders": f"{h.orders:,}",
        "aov": f"${h.aov:,.2f}",
        "margin": f"{h.gross_margin_pct:.0f}%",
        "growth": f"{h.growth:+.0%}",
        "repeat_pct": f"{h.repeat_customers_pct:.0f}%",
        "repeat_rev_pct": f"{h.repeat_revenue_pct:.0f}%",
        "per_repeat": f"${h.revenue_per_repeat:,.0f}",
        "per_one": f"${h.revenue_per_one_time:,.0f}",
        "worth_x": f"{h.revenue_per_repeat / h.revenue_per_one_time:.1f}",
        "month1": f"{h.month1_retention_pct:.1f}%",
        "one_in": str(round(100 / h.month1_retention_pct)),
        "best_month": f"{h.best_month:%B %Y}",
        "best_rev": charts.money(h.best_month_revenue),
        "top_cat": html.escape(h.top_category),
        "top_cat_share": f"{h.top_category_share:.0%}",
        "summer": f"{h.outdoor_summer:.0%}",
        "winter": f"{h.outdoor_winter:.0%}",
        "late_score": f"{h.late_score:.2f}",
        "on_time_score": f"{h.on_time_score:.2f}",
        "star_gap": f"{h.on_time_score - h.late_score:.1f}",
        "late_low": f"{h.late_low_star_pct:.0f}%",
        "on_time_low": f"{h.on_time_low_star_pct:.0f}%",
        "remote_days": f"{h.remote_days:.1f}",
        "other_days": f"{h.other_days:.1f}",
        "remote_x": f"{h.remote_days / h.other_days:.0f}",
        "remote_late": f"{h.remote_late_pct:.0f}%",
        "other_late": f"{h.other_late_pct:.0f}%",
        "lighting": f"{h.lighting_return_pct:.1f}%",
        "other_returns": f"{h.other_return_pct:.1f}%",
        "lighting_x": f"{h.lighting_return_pct / h.other_return_pct:.0f}",
        "lines": f"{counts['lines']:,}",
        "orders_all": f"{counts['orders_all']:,}",
        "customers": f"{counts['customers']:,}",
        "accounts": f"{counts['accounts']:,}",
        "dupes": f"{counts['accounts'] - counts['customers']:,}",
        "body_class": "print" if for_print else "web",
        "mobile_js": "" if for_print else MOBILE_JS,
        **{f"chart_{name}": chart for name, chart in figs.items()},
    }
    return PAGE.substitute(values)


def find_browser() -> str | None:
    """Locate Chrome or Edge for printing the PDF."""
    if os.getenv("CHROME_PATH"):
        return os.environ["CHROME_PATH"]
    for candidate in BROWSER_CANDIDATES:
        if Path(candidate).is_file():
            return candidate
        if found := shutil.which(candidate):
            return found
    return None


def print_pdf(html_text: str, pdf_path: Path) -> None:
    """Print HTML to PDF with headless Chrome/Edge, using a throwaway browser profile."""
    browser = find_browser()
    if browser is None:
        raise RuntimeError("Chrome or Edge not found; set CHROME_PATH or use --no-pdf")
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "print.html"
        page.write_text(html_text, encoding="utf-8")
        subprocess.run(
            [
                browser,
                "--headless=new",
                "--disable-gpu",
                "--no-pdf-header-footer",
                "--print-to-pdf-no-header",
                f"--user-data-dir={Path(tmp) / 'profile'}",
                f"--print-to-pdf={pdf_path}",
                "--virtual-time-budget=20000",
                page.as_uri(),
            ],
            check=True,
            capture_output=True,
            timeout=180,
        )
    if not pdf_path.exists() or pdf_path.stat().st_size == 0:
        raise RuntimeError(f"the browser did not write {pdf_path}")


def build_site(out_dir: Path = SITE_DIR, pdf: bool = True) -> list[Path]:
    """Write the web page (and the PDF) into out_dir. Returns the files written."""
    out_dir.mkdir(parents=True, exist_ok=True)
    index = out_dir / "index.html"
    index.write_text(build_html(), encoding="utf-8", newline="\n")
    written = [index]
    if pdf:
        pdf_path = out_dir / PDF_NAME
        print_pdf(build_html(for_print=True), pdf_path)
        written.append(pdf_path)
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the static case study (web page + PDF).")
    parser.add_argument("--no-pdf", action="store_true", help="skip the PDF")
    args = parser.parse_args()
    for path in build_site(pdf=not args.no_pdf):
        print(f"wrote {path.relative_to(PROJECT_ROOT)} ({path.stat().st_size / 1024:,.0f} KB)")


if __name__ == "__main__":
    main()
