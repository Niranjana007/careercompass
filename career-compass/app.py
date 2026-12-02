"""Career Compass - Streamlit entry point.

Run with:
    streamlit run app.py
"""
from __future__ import annotations

from pathlib import Path

import streamlit as st

from career_compass.ui import state
from career_compass.ui.theme import GLOBAL_CSS

ASSETS = Path(__file__).resolve().parent / "assets"

st.set_page_config(page_title="Career Compass", page_icon=str(ASSETS / "compass_icon.svg"), layout="wide",
                   initial_sidebar_state="expanded")
st.logo(str(ASSETS / "compass_logo.svg"), size="large", icon_image=str(ASSETS / "compass_icon.svg"))
st.html(GLOBAL_CSS)

pages = {
    "Career Compass": [
        st.Page("app_pages/home.py", title="Home", icon=":material/home:", default=True),
        st.Page("app_pages/resume.py", title="1. Resume Analysis", icon=":material/description:"),
        st.Page("app_pages/job_match.py", title="2. Job Match & Gaps", icon=":material/fact_check:"),
        st.Page("app_pages/compare.py", title="3. Role Comparison", icon=":material/compare_arrows:"),
        st.Page("app_pages/dashboard.py", title="4. Career Dashboard", icon=":material/dashboard:"),
        st.Page("app_pages/market.py", title="5. Skill Market Trends", icon=":material/trending_up:"),
    ],
    "Information": [
        st.Page("app_pages/about.py", title="Method, Data & Privacy", icon=":material/policy:"),
    ],
}
nav = st.navigation(pages)

with st.sidebar:
    st.markdown("### Session")
    profile = state.get_profile()
    jd = state.get_jd()
    result = state.get_result()
    if profile is not None and state.profile_confirmed():
        st.markdown(f":material/check_circle: **Profile confirmed** - {len(profile.skills)} skills")
    elif profile is not None:
        st.markdown(":material/pending: Profile extracted - **awaiting your review**")
    else:
        st.markdown(":material/radio_button_unchecked: No resume yet")
    if jd is not None:
        st.markdown(f":material/work: **Job:** {jd.title or 'untitled'}")
    if result is not None:
        st.markdown(f":material/speed: **Score:** {result.score:.0f}/100 ({result.band})")

    st.divider()
    st.radio(
        "Text-similarity method",
        options=["auto", "tfidf"],
        format_func=lambda v: {"auto": "Auto (embeddings if installed)", "tfidf": "TF-IDF only (fast)"}[v],
        key="backend_choice",
        help="Embeddings capture meaning (e.g. 'built predictive models' ~ 'machine learning'). They are used only "
             "if sentence-transformers and the model are available locally; otherwise TF-IDF is used.",
    )
    if st.session_state.get("backend_choice", "auto") == "auto":
        b = state.backend()
        st.caption(f"Active: {b.label}")
    st.divider()
    if st.button("Clear this session", icon=":material/delete_sweep:",
                 help="Forget the resume, job description and results held in memory for this browser session. "
                      "Saved analyses are managed on the Career Dashboard."):
        state.clear_session()
        st.rerun()
    st.caption("Resume text is processed in memory and never written to disk. "
               "Scores are similarity indicators, not hiring probabilities.")

nav.run()
