import streamlit as st

from career_compass.config import SCORE_WEIGHTS
from career_compass.ui.theme import HERO_HTML

st.html(HERO_HTML)
st.write("")

c_start, c_demo, _ = st.columns([1.2, 1.5, 2.3])
if c_start.button("Start with my resume", type="primary", icon=":material/rocket_launch:", width="stretch"):
    st.switch_page("app_pages/resume.py")
if c_demo.button("See a demo in one click", icon=":material/play_circle:", width="stretch",
                 help="Loads a fictional resume, matches it to a fictional Data Scientist job and opens the results."):
    from career_compass.jd_analysis import analyze_job_description
    from career_compass.matching import compute_match
    from career_compass.recommendations import recommend
    from career_compass.ui import components, state

    components.load_sample_profile()
    jd_name = "JD01_data_scientist_mid.txt"
    jd_text = state.read_sample("jd", jd_name)
    st.session_state["jd_text"] = jd_text
    st.session_state["jd_source"] = f"SYNTHETIC: {jd_name}"
    st.session_state["jd_text_ver"] = st.session_state.get("jd_text_ver", 0) + 1
    jd = analyze_job_description(jd_text, taxonomy=state.taxonomy())
    state.set_jd(jd)
    result = compute_match(state.get_profile(), jd, backend=state.backend(), taxonomy=state.taxonomy())
    state.set_result(result, recommend(result))
    st.switch_page("app_pages/job_match.py")
st.caption("The demo uses fictional (synthetic) data - nothing about you is needed.")

st.markdown(
    "Career Compass extracts structured information from your resume, analyses a job description, and compares "
    "the two with a **transparent, documented scoring method**. It highlights matched, related and missing skills "
    "and turns the gaps into prioritised learning suggestions."
)

c1, c2, c3 = st.columns(3)
with c1:
    with st.container(border=True):
        st.markdown("##### :material/description: 1. Add your resume")
        st.markdown("Upload a PDF, DOCX or TXT file (or paste text). Review and correct what was extracted.")
        st.page_link("app_pages/resume.py", label="Resume Analysis", icon=":material/arrow_forward:")
with c2:
    with st.container(border=True):
        st.markdown("##### :material/fact_check: 2. Match a job")
        st.markdown("Paste or upload a job description. Confirm required and preferred skills, then run the match.")
        st.page_link("app_pages/job_match.py", label="Job Match & Gaps", icon=":material/arrow_forward:")
with c3:
    with st.container(border=True):
        st.markdown("##### :material/dashboard: 3. Plan your learning")
        st.markdown("Compare roles, save analyses, track a learning plan and explore skill-demand trends.")
        st.page_link("app_pages/dashboard.py", label="Career Dashboard", icon=":material/arrow_forward:")

st.divider()
left, right = st.columns([3, 2])
with left:
    st.markdown("##### How the compatibility score works")
    st.markdown(
        "\n".join(f"- **{k.replace('_', ' ').capitalize()}** - {v:.0%}" for k, v in SCORE_WEIGHTS.items())
        + "\n\nSkill credit: exact match 1.0 · implied by a more specific skill 1.0 · related skill 0.5 · missing 0. "
          "Components that a job description doesn't specify are excluded and the weights renormalised. "
          "Every component is shown with its calculation."
    )
    st.page_link("app_pages/about.py", label="Full method, data provenance and privacy", icon=":material/policy:")
with right:
    st.markdown("##### Responsible use")
    st.warning(
        "The score is an **application-specific similarity indicator**, not a probability of being hired. "
        "Resume parsing can be imperfect - always review the extracted information. Recommendations are "
        "informational, not guarantees.",
        icon=":material/balance:",
    )
    st.info(
        "**No resume? Try a sample.** Each page offers fictional, clearly labelled **synthetic** resumes and job "
        "descriptions so you can explore the workflow without sharing personal data.",
        icon=":material/science:",
    )
