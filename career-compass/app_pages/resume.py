import pandas as pd
import streamlit as st

from career_compass.parsing import ParsingError, extract_text
from career_compass.resume_extraction import extract_profile
from career_compass.textutils import EDUCATION_LEVELS
from career_compass.ui import charts, components, state

st.title(":material/description: Resume Analysis")
st.caption("Step 1 - add a resume, review the extracted information, correct anything that is wrong, then confirm.")
components.workflow_steps("resume")

tax = state.taxonomy()


def _load_text(text: str, source: str) -> None:
    st.session_state["resume_text"] = text
    st.session_state["resume_source"] = source
    st.session_state["resume_text_ver"] = st.session_state.get("resume_text_ver", 0) + 1
    st.session_state.pop("profile", None)
    st.session_state["profile_confirmed"] = False
    state.clear_result()


# --------------------------------------------------------------------------- input
mode = st.segmented_control("Resume source", ["Upload a file", "Paste text", "Use a synthetic sample"],
                            default="Upload a file", key="resume_mode")
if mode == "Upload a file":
    up = st.file_uploader("Resume file", type=["pdf", "docx", "txt", "md"],
                          help="Text-based PDF, Word (.docx) or plain text, up to 5 MB. Scanned images are not supported.")
    if up is not None and st.session_state.get("resume_loaded_key") != (up.name, up.size):
        try:
            _load_text(extract_text(up.getvalue(), up.name), up.name)
            st.session_state["resume_loaded_key"] = (up.name, up.size)
        except ParsingError as exc:
            st.error(str(exc), icon=":material/error:")
elif mode == "Paste text":
    pasted = st.text_area("Paste your resume text", height=220, key="resume_paste")
    if st.button("Use this text", type="primary", disabled=len(pasted.strip()) < 30):
        _load_text(pasted.strip(), "pasted text")
elif mode == "Use a synthetic sample":
    samples = state.sample_files("resume")
    if not samples:
        st.warning("No samples found. Run `python scripts/generate_synthetic_data.py`.")
    else:
        choice = st.selectbox("Synthetic resume", samples, format_func=state.pretty_sample_name)
        st.caption(":material/science: " + state.SYNTHETIC_BADGE)
        if st.button("Load sample", type="primary"):
            _load_text(state.read_sample("resume", choice), f"SYNTHETIC: {choice}")

text = st.session_state.get("resume_text")
if not text:
    st.write("")
    components.sample_resume_picker("resume_quick")
    with st.expander("What makes a resume easy to read for Career Compass?", icon=":material/tips_and_updates:"):
        st.markdown(
            "- Use clear section headings: **Experience, Education, Skills, Projects, Certifications**.\n"
            "- Put dates on each job, like `Jan 2022 – Present` or `2019 – 2021`.\n"
            "- Mention tools inside your experience bullets, not only in a skills list. They then count as "
            "*demonstrated*.\n"
            "- Use a text-based PDF or Word file. Scanned images can't be read.")
    st.stop()

# --------------------------------------------------------------------------- text review
source = st.session_state.get("resume_source", "")
if source.startswith("SYNTHETIC"):
    st.caption(f":material/science: Loaded {source} - fictional demonstration data.")
with st.expander("Extracted text - review and edit before analysis", expanded=state.get_profile() is None):
    st.caption("Layouts with columns or tables can be extracted out of order. Fix anything important here; "
               "the edited text is what gets analysed. Nothing is saved to disk.")
    edited = st.text_area("Resume text", value=text, height=320, label_visibility="collapsed",
                          key=f"resume_text_area_{st.session_state.get('resume_text_ver', 0)}")
    if st.button("Extract information", type="primary", icon=":material/auto_awesome:"):
        st.session_state["resume_text"] = edited
        with st.spinner("Extracting skills, experience and education…"):
            state.set_profile(extract_profile(edited, taxonomy=tax))
        st.rerun()

profile = state.get_profile()
if profile is None:
    st.info("Click **Extract information** to analyse the text.", icon=":material/info:")
    st.stop()

# --------------------------------------------------------------------------- summary
st.subheader("Extracted profile")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Skills identified", len(profile.skills))
m2.metric("Experience", f"{profile.years_experience:g} yrs" if profile.years_experience is not None else "Not found")
m3.metric("Highest education", profile.highest_education_label or "Not found")
m4.metric("Certifications", len(profile.certifications))
if profile.name:
    st.caption(f"Detected name: **{profile.name}** · contact details detected: "
               f"{', '.join(k for k, v in profile.contact.items() if v) or 'none'} "
               "(shown here only; never stored or included in reports).")

# --------------------------------------------------------------------------- review form
ver = st.session_state.get("profile_version", 0)
with st.form(f"profile_form_{ver}"):
    st.markdown("##### Review and correct")
    st.caption("Remove skills that were detected by mistake and add any that were missed "
               "(type a new skill name and press Enter to add one that isn't in the list).")
    all_skills = sorted(set(tax.skills) | set(profile.skills), key=str.lower)
    chosen = st.multiselect("Skills", options=all_skills, default=list(profile.skills),
                            accept_new_options=True, placeholder="Add skills…")
    c1, c2 = st.columns(2)
    years = c1.number_input("Years of professional experience", min_value=0.0, max_value=50.0, step=0.5,
                            value=float(profile.years_experience or 0.0),
                            help=f"Detected: {profile.years_method}.")
    levels = [None, 1, 2, 3, 4]
    edu = c2.selectbox("Highest education level", levels,
                       index=levels.index(profile.highest_education_level),
                       format_func=lambda v: "Not specified" if v is None else EDUCATION_LEVELS[v])
    submitted = st.form_submit_button("Confirm profile", type="primary", icon=":material/check:")
if submitted:
    profile.set_skills(chosen, taxonomy=tax)
    if abs(years - (profile.years_experience or 0.0)) > 1e-9:
        profile.years_experience = years
        profile.years_method = "entered by you"
    profile.highest_education_level = edu
    state.set_profile(profile, confirmed=True)
    st.rerun()

if state.profile_confirmed():
    st.success("Profile confirmed. Next: match it against a job description.", icon=":material/check_circle:")
    st.page_link("app_pages/job_match.py", label="Go to Job Match & Gaps", icon=":material/arrow_forward:")
else:
    st.warning("Please review the details above and click **Confirm profile**.", icon=":material/pending:")

# --------------------------------------------------------------------------- details
tab_sk, tab_exp, tab_edu, tab_proj, tab_sec = st.tabs(
    ["Skills", "Experience", "Education & certifications", "Projects", "Detected sections"])
with tab_sk:
    rows = [{"Skill": s.name, "Category": s.category,
             "evidence": "Demonstrated in experience/projects" if s.demonstrated else "Listed only",
             "Found in": ", ".join(s.sections) or "added by you",
             "Evidence": s.evidence[0] if s.evidence else ""} for s in profile.skills.values()]
    if rows:
        df = pd.DataFrame(rows)
        left, right = st.columns([2, 3])
        with left:
            st.plotly_chart(charts.skills_by_category(df.rename(columns={"Category": "category", "Skill": "skill"})))
        with right:
            st.dataframe(df.drop(columns=["evidence"]).sort_values(["Category", "Skill"]), hide_index=True, height=420)
        st.caption("'Demonstrated' = the skill appears in your experience or project descriptions, not only in a "
                   "skills list. Recruiters and the evidence map both benefit from demonstrated skills.")
    else:
        st.info("No skills detected yet. Add them in the form above.")
with tab_exp:
    st.markdown(f"**Estimated experience:** {profile.years_experience if profile.years_experience is not None else 'not found'} "
                f"years - {profile.years_method}.")
    if profile.stated_years:
        st.caption(f"Your summary states {profile.stated_years:g} years.")
    if profile.experience:
        st.dataframe(pd.DataFrame([{"Role / line": e.title, "Dates": e.date_text, "Months": e.months,
                                    "Current": e.open_ended} for e in profile.experience]), hide_index=True)
    st.caption("Assumptions: year-only dates are treated as mid-year; 'Present' means today; overlapping roles are "
               "counted once.")
with tab_edu:
    if profile.education:
        st.dataframe(pd.DataFrame([{"Level": e.level_label, "Degree": e.degree_text, "Field(s)": ", ".join(e.fields),
                                    "Year": e.year, "Line": e.line} for e in profile.education]), hide_index=True)
    else:
        st.info("No degree detected.")
    st.markdown("**Certifications**")
    st.write(profile.certifications or "None detected.")
with tab_proj:
    st.write(profile.projects or "No projects section detected.")
with tab_sec:
    st.caption("Section headers recognised in the resume. Unrecognised headers fall into the preceding section.")
    for name, body in profile.sections.items():
        with st.expander(f"{name} ({len(body.split())} words)"):
            st.text(body[:3000])
