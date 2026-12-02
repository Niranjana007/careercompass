"""Streamlit session-state helpers and cached resources shared by all pages."""
from __future__ import annotations

import streamlit as st

from ..config import SYNTHETIC_JDS_DIR, SYNTHETIC_RESUMES_DIR
from ..jd_analysis import JobRequirements
from ..matching import MatchResult
from ..resume_extraction import ResumeProfile
from ..semantic import TfidfBackend, _reference_corpus, get_backend
from ..taxonomy import load_taxonomy

SYNTHETIC_BADGE = "SYNTHETIC sample - fictional data for demonstration"


@st.cache_resource(show_spinner=False)
def taxonomy():
    return load_taxonomy()


@st.cache_resource(show_spinner="Loading the text-similarity model…")
def _auto_backend():
    return get_backend(prefer_embeddings=True)


@st.cache_resource(show_spinner=False)
def _tfidf_backend():
    return TfidfBackend(_reference_corpus())


def backend():
    """Backend chosen in the sidebar: 'auto' (embeddings if available) or 'tfidf'."""
    if st.session_state.get("backend_choice", "auto") == "tfidf":
        return _tfidf_backend()
    return _auto_backend()


def sample_files(kind: str) -> list[str]:
    folder = SYNTHETIC_RESUMES_DIR if kind == "resume" else SYNTHETIC_JDS_DIR
    if not folder.exists():
        return []
    return sorted(p.name for p in folder.glob("*.txt"))


def read_sample(kind: str, name: str) -> str:
    folder = SYNTHETIC_RESUMES_DIR if kind == "resume" else SYNTHETIC_JDS_DIR
    return (folder / name).read_text(encoding="utf-8")


def pretty_sample_name(name: str) -> str:
    stem = name.rsplit(".", 1)[0]
    code, *rest = stem.split("_")
    return f"{code} - {' '.join(rest).replace('ml', 'ML').replace('nlp', 'NLP').replace('bi ', 'BI ').title()}"


# ------------------------------------------------------------------ profile
def get_profile() -> ResumeProfile | None:
    return st.session_state.get("profile")


def set_profile(profile: ResumeProfile, confirmed: bool = False) -> None:
    st.session_state["profile"] = profile
    st.session_state["profile_confirmed"] = confirmed
    st.session_state["profile_version"] = st.session_state.get("profile_version", 0) + (0 if confirmed else 1)
    clear_result()


def profile_confirmed() -> bool:
    return bool(st.session_state.get("profile_confirmed")) and get_profile() is not None


# ---------------------------------------------------------------------- JD
def get_jd() -> JobRequirements | None:
    return st.session_state.get("jd")


def set_jd(jd: JobRequirements) -> None:
    st.session_state["jd"] = jd
    st.session_state["jd_version"] = st.session_state.get("jd_version", 0) + 1
    clear_result()


# ------------------------------------------------------------------ result
def get_result() -> MatchResult | None:
    return st.session_state.get("result")


def set_result(result: MatchResult, recs: list) -> None:
    st.session_state["result"] = result
    st.session_state["recs"] = recs
    st.session_state["saved_analysis_id"] = None


def clear_result() -> None:
    for k in ("result", "recs", "saved_analysis_id"):
        st.session_state.pop(k, None)


def clear_session() -> None:
    """Forget the resume, job description and results held in this browser session."""
    for k in list(st.session_state.keys()):
        if k != "backend_choice":
            del st.session_state[k]


def require_profile(key: str = "page") -> ResumeProfile | None:
    """Return the confirmed profile, or show an interactive 'get started' card and return None."""
    profile = get_profile()
    if profile is None or not profile_confirmed():
        from .components import get_started_card  # local import avoids a circular import

        if profile is not None:
            st.warning("Your resume has been extracted but not confirmed yet.", icon=":material/pending:")
            if st.button("Review and confirm my profile", type="primary", icon=":material/fact_check:",
                         key=f"review_{key}"):
                st.switch_page("app_pages/resume.py")
        else:
            get_started_card(key)
        return None
    return profile
