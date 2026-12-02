"""UI smoke tests using Streamlit's AppTest harness (no browser needed).

They drive the real pages through the main workflow with synthetic samples and
assert that no page raises an exception.
"""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from career_compass import storage

APP = str(Path(__file__).resolve().parents[1] / "app.py")
TIMEOUT = 120


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DB_PATH", tmp_path / "ui.db")
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.session_state["backend_choice"] = "tfidf"
    at.run()
    assert not at.exception
    return at


def go(at, page):
    at.switch_page(page)
    at.run()
    assert not at.exception, at.exception
    return at


def click(at, label):
    btn = next(b for b in at.button if b.label == label)
    btn.click()
    at.run()
    assert not at.exception, at.exception


def test_home_renders(app):
    assert any("How the compatibility score works" in m.value for m in app.markdown)


@pytest.mark.parametrize("page", ["app_pages/about.py", "app_pages/dashboard.py", "app_pages/compare.py",
                                  "app_pages/job_match.py"])
def test_pages_render_without_profile(app, page):
    go(app, page)


def test_full_workflow(app):
    at = go(app, "app_pages/resume.py")
    at.segmented_control(key="resume_mode").set_value("Use a synthetic sample")
    at.run()
    at.selectbox[0].set_value("R01_data_scientist_mid.txt")
    at.run()
    click(at, "Load sample")
    click(at, "Extract information")
    assert at.session_state["profile"] is not None
    click(at, "Confirm profile")
    assert at.session_state["profile_confirmed"]

    at = go(at, "app_pages/job_match.py")
    at.segmented_control(key="jd_mode").set_value("Use a synthetic sample")
    at.run()
    at.selectbox[0].set_value("JD01_data_scientist_mid.txt")
    at.run()
    click(at, "Load sample")
    click(at, "Analyse job description")
    click(at, "Run match")
    result = at.session_state["result"]
    assert 0 <= result.score <= 100
    click(at, "Save analysis")
    assert at.session_state["saved_analysis_id"]
    click(at, "Add all to learning plan")

    at = go(at, "app_pages/compare.py")
    click(at, "Compare")
    assert len(at.session_state["comparison"]) >= 2

    at = go(at, "app_pages/dashboard.py")
    assert storage.list_analyses()


def test_market_page(app):
    go(app, "app_pages/market.py")
