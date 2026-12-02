"""Reusable interactive UI pieces: the workflow stepper and the 'get started' card."""
from __future__ import annotations

import streamlit as st

from .. import storage
from ..resume_extraction import extract_profile
from . import state

QUICKSTART_SAMPLE = "R01_data_scientist_mid.txt"

STEPS = [
    ("resume", "Resume", "app_pages/resume.py", ":material/description:"),
    ("match", "Job Match", "app_pages/job_match.py", ":material/fact_check:"),
    ("plan", "Learning Plan", "app_pages/dashboard.py", ":material/school:"),
]


def _step_done() -> dict[str, bool]:
    try:
        has_plan = bool(storage.list_learning_items())
    except Exception:  # noqa: BLE001 - never break the page over a status badge
        has_plan = False
    return {
        "resume": state.profile_confirmed(),
        "match": state.get_result() is not None,
        "plan": has_plan,
    }


def workflow_steps(active: str) -> None:
    """Clickable three-step progress tracker shown under the page title."""
    done = _step_done()
    cols = st.columns(len(STEPS))
    for i, (col, (key, label, page, icon)) in enumerate(zip(cols, STEPS), 1):
        mark = "✓" if done[key] else str(i)
        is_active = key == active
        with col:
            clicked = st.button(f"{mark}  {label}", key=f"step_{active}_{key}", icon=icon,
                                type="primary" if is_active else ("secondary" if done[key] else "tertiary"),
                                width="stretch", help="You are here" if is_active else f"Go to {label}")
            if clicked and not is_active:
                st.switch_page(page)


SAMPLE_RESUMES = [
    ("Data Scientist", "R01_data_scientist_mid.txt", ":material/insights:"),
    ("Data Analyst", "R03_data_analyst_mid.txt", ":material/bar_chart:"),
    ("ML Engineer", "R05_ml_engineer_senior.txt", ":material/memory:"),
    ("Data Engineer", "R06_data_engineer_mid.txt", ":material/database:"),
]
SAMPLE_JOBS = [
    ("Data Scientist", "JD01_data_scientist_mid.txt", ":material/insights:"),
    ("Data Analyst", "JD03_data_analyst_mid.txt", ":material/bar_chart:"),
    ("ML Engineer", "JD05_ml_engineer_mid.txt", ":material/memory:"),
    ("Data Engineer", "JD07_data_engineer_mid.txt", ":material/database:"),
    ("NLP Engineer", "JD09_nlp_engineer_mid.txt", ":material/translate:"),
    ("BI Developer", "JD11_bi_developer_mid.txt", ":material/dashboard:"),
]


def load_sample_profile(name: str = QUICKSTART_SAMPLE, confirm: bool = True) -> None:
    """Load and extract a synthetic sample resume in one click (optionally confirming it)."""
    text = state.read_sample("resume", name)
    st.session_state["resume_text"] = text
    st.session_state["resume_source"] = f"SYNTHETIC: {name}"
    st.session_state["resume_text_ver"] = st.session_state.get("resume_text_ver", 0) + 1
    state.set_profile(extract_profile(text, taxonomy=state.taxonomy()))
    if confirm:
        state.set_profile(state.get_profile(), confirmed=True)


def sample_resume_picker(key: str) -> None:
    """Card with one-click sample resumes (shown while the resume page is empty)."""
    with st.container(border=True):
        st.markdown("#### :material/bolt: No resume handy? Try one in one click")
        st.caption("These are fictional (synthetic) resumes. Clicking one loads it and extracts the information "
                   "so you can see the review step straight away.")
        cols = st.columns(len(SAMPLE_RESUMES))
        for col, (label, fname, icon) in zip(cols, SAMPLE_RESUMES):
            if col.button(label, icon=icon, key=f"{key}_{fname}", width="stretch"):
                load_sample_profile(fname, confirm=False)
                st.toast(f"Loaded sample resume: {label} (fictional)", icon="🧪")
                st.rerun()


def sample_job_picker(key: str, run_match) -> None:
    """Card with one-click sample job descriptions; loads, analyses and runs the match."""
    with st.container(border=True):
        st.markdown("#### :material/bolt: Or pick a sample job and see your match instantly")
        st.caption("Fictional (synthetic) job descriptions. One click loads the job, finds its requirements and "
                   "runs the match - you can still edit the requirements afterwards.")
        cols = st.columns(3)
        for i, (label, fname, icon) in enumerate(SAMPLE_JOBS):
            if cols[i % 3].button(label, icon=icon, key=f"{key}_{fname}", width="stretch"):
                run_match(fname)
                st.rerun()


def get_started_card(key: str) -> None:
    """Shown on pages that need a confirmed resume profile first."""
    with st.container(border=True):
        left, right = st.columns([1, 6], vertical_alignment="center")
        left.markdown("<div style='font-size:3.2rem;text-align:center'>🧭</div>", unsafe_allow_html=True)
        with right:
            st.markdown("#### First, tell Career Compass about yourself")
            st.markdown("This page compares **your resume** with jobs. Add your resume to begin, or try it "
                        "instantly with a pretend (synthetic) sample resume.")
        b1, b2, _ = st.columns([1.3, 1.6, 2])
        if b1.button("Upload my resume", type="primary", icon=":material/upload_file:", key=f"gs_upload_{key}",
                     width="stretch"):
            st.switch_page("app_pages/resume.py")
        if b2.button("Try with a sample resume", icon=":material/science:", key=f"gs_sample_{key}",
                     width="stretch", help="Loads a fictional Data Scientist resume and confirms it for you."):
            load_sample_profile()
            st.toast("Loaded a synthetic sample resume (fictional data).", icon="🧪")
            st.rerun()
        st.caption("🧪 Sample resumes are fictional. Your own resume is processed in memory only and never saved.")
