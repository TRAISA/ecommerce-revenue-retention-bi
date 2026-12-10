"""Smoke test: the dashboard renders every tab from the committed CSVs without errors."""

from __future__ import annotations

from streamlit.testing.v1 import AppTest

from retention_bi.config import PROJECT_ROOT


def test_dashboard_renders_without_errors():
    app = AppTest.from_file(str(PROJECT_ROOT / "app" / "streamlit_app.py"), default_timeout=60)
    app.run()
    assert not app.exception
    assert [t.label for t in app.tabs] == ["Executive Overview", "Customer Retention", "Operations"]
    assert len(app.metric) == 11  # 5 overview cards + 3 retention + 3 operations
