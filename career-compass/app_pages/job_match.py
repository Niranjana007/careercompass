import pandas as pd
import streamlit as st

from career_compass import storage
from career_compass.config import EVIDENCE_MIN_SIMILARITY
from career_compass.jd_analysis import analyze_job_description
from career_compass.matching import compute_match
from career_compass.parsing import ParsingError, extract_text
from career_compass.recommendations import recommend, strengths
from career_compass.report import DISCLAIMER, build_markdown_report, build_pdf_report
from career_compass.textutils import EDUCATION_LEVELS
from career_compass.ui import charts, components, state

st.title(":material/fact_check: Job Match & Skill Gaps")
st.caption("Step 2 - add a job description, confirm what it asks for, and see how your profile aligns.")
components.workflow_steps("match")

profile = state.require_profile("match")
if profile is None:
    st.stop()
tax = state.taxonomy()

STATUS_LABEL = {"matched": "✅ Matched", "inferred": "🟢 Inferred", "partial": "🟡 Partial", "missing": "❌ Missing"}


def _load_jd_text(text: str, source: str) -> None:
    st.session_state["jd_text"] = text
    st.session_state["jd_source"] = source
    st.session_state["jd_text_ver"] = st.session_state.get("jd_text_ver", 0) + 1
    st.session_state.pop("jd", None)
    state.clear_result()


# --------------------------------------------------------------------------- input
mode = st.segmented_control("Job description source", ["Paste text", "Upload a file", "Use a synthetic sample"],
                            default="Paste text", key="jd_mode")
if mode == "Paste text":
    pasted = st.text_area("Paste the job description", height=220, key="jd_paste")
    if st.button("Use this text", type="primary", disabled=len(pasted.strip()) < 30):
        _load_jd_text(pasted.strip(), "pasted text")
elif mode == "Upload a file":
    up = st.file_uploader("Job description file", type=["pdf", "docx", "txt", "md"])
    if up is not None and st.session_state.get("jd_loaded_key") != (up.name, up.size):
        try:
            _load_jd_text(extract_text(up.getvalue(), up.name), up.name)
            st.session_state["jd_loaded_key"] = (up.name, up.size)
        except ParsingError as exc:
            st.error(str(exc), icon=":material/error:")
elif mode == "Use a synthetic sample":
    samples = state.sample_files("jd")
    choice = st.selectbox("Synthetic job description", samples, format_func=state.pretty_sample_name)
    st.caption(":material/science: " + state.SYNTHETIC_BADGE)
    if st.button("Load sample", type="primary", disabled=not samples):
        _load_jd_text(state.read_sample("jd", choice), f"SYNTHETIC: {choice}")



def _quick_match(fname: str) -> None:
    """One click: load a sample job, analyse it and run the match."""
    text = state.read_sample("jd", fname)
    _load_jd_text(text, f"SYNTHETIC: {fname}")
    jd_new = analyze_job_description(text, taxonomy=tax)
    state.set_jd(jd_new)
    res = compute_match(profile, jd_new, backend=state.backend(), taxonomy=tax)
    state.set_result(res, recommend(res))
    st.toast(f"Matched against a sample job: {jd_new.title} (fictional)", icon="🎯")


jd_text = st.session_state.get("jd_text")
if not jd_text:
    st.write("")
    components.sample_job_picker("jd_quick", _quick_match)
    st.stop()
with st.expander("Try a different sample job in one click", icon=":material/bolt:"):
    components.sample_job_picker("jd_quick_again", _quick_match)

with st.expander("Job description text - review and edit", expanded=state.get_jd() is None):
    edited = st.text_area("Job description", value=jd_text, height=300, label_visibility="collapsed",
                          key=f"jd_text_area_{st.session_state.get('jd_text_ver', 0)}")
    if st.button("Analyse job description", type="primary", icon=":material/auto_awesome:"):
        st.session_state["jd_text"] = edited
        state.set_jd(analyze_job_description(edited, taxonomy=tax))
        st.rerun()

jd = state.get_jd()
if jd is None:
    st.info("Click **Analyse job description** to extract its requirements.", icon=":material/info:")
    st.stop()

# --------------------------------------------------------------------------- JD review
st.subheader("Job requirements")
if not jd.sections_found:
    st.caption("No standard section headers (e.g. 'Requirements', 'Nice to have') were found, so every detected "
               "skill was treated as required. Please move preferred skills across below.")
ver = st.session_state.get("jd_version", 0)
with st.form(f"jd_form_{ver}"):
    st.caption("Check that required and preferred skills are classified correctly - job descriptions are often "
               "ambiguous. Add or remove skills as needed.")
    title = st.text_input("Job title", value=jd.title or "")
    options = sorted(set(tax.skills) | set(jd.skills), key=str.lower)
    req = st.multiselect("Required skills", options, default=jd.required_skills, accept_new_options=True)
    pref = st.multiselect("Preferred / nice-to-have skills", options, default=jd.preferred_skills,
                          accept_new_options=True)
    c1, c2 = st.columns(2)
    years = c1.number_input("Minimum years of experience (0 = not specified)", min_value=0.0, max_value=30.0,
                            step=0.5, value=float(jd.min_years or 0.0),
                            help=f"Detected from: {jd.years_evidence}" if jd.years_evidence else "Not stated in the text.")
    levels = [None, 1, 2, 3, 4]
    edu = c2.selectbox("Minimum education", levels, index=levels.index(jd.education_level),
                       format_func=lambda v: "Not specified" if v is None else EDUCATION_LEVELS[v],
                       help=f"Detected from: {jd.education_evidence}" if jd.education_evidence else "Not stated.")
    run = st.form_submit_button("Run match", type="primary", icon=":material/play_arrow:")
if run:
    jd.title = title.strip() or None
    jd.set_skills(req, [p for p in pref if p not in req], taxonomy=tax)
    jd.min_years = years or None
    jd.education_level = edu
    with st.spinner("Comparing your profile with the job requirements…"):
        result = compute_match(profile, jd, backend=state.backend(), taxonomy=tax)
        state.set_result(result, recommend(result))
    st.rerun()

with st.expander("Why were these skills detected?"):
    rows = [{"Skill": s.name, "Importance": s.importance, "Section": ", ".join(s.sections) or "-",
             "Text": s.evidence[0] if s.evidence else "(added by you)"} for s in jd.skills.values()]
    st.dataframe(pd.DataFrame(rows), hide_index=True)

result = state.get_result()
if result is None:
    st.info("Confirm the requirements and click **Run match**.", icon=":material/info:")
    st.stop()
recs = st.session_state.get("recs", [])

# --------------------------------------------------------------------------- results
st.divider()
st.subheader(f"Results - {result.job_title or 'target role'}")
g, c = st.columns([2, 3])
with g:
    st.plotly_chart(charts.score_gauge(result.score, result.band))
    st.caption(DISCLAIMER)
with c:
    st.plotly_chart(charts.component_bars(result))
    st.plotly_chart(charts.skill_status_bars(result))
for note in result.notes:
    st.caption(f":material/info: {note}")

with st.expander("How this score was calculated", icon=":material/calculate:"):
    st.dataframe(pd.DataFrame([{
        "Component": comp.label,
        "Value (0-100)": None if comp.value is None else round(comp.value, 1),
        "Base weight": f"{comp.base_weight:.0%}",
        "Weight used": f"{comp.weight:.0%}" if comp.value is not None else "excluded",
        "Contribution": round(comp.contribution, 1),
        "Explanation": comp.explanation,
    } for comp in result.components]), hide_index=True)
    st.markdown(f"**Total = Σ value × weight used = {result.score:.1f}**. Skill credit: matched 1 · inferred 1 · "
                f"partial 0.5 · missing 0. Text similarity: {result.backend_label}.")

tabs = st.tabs(["Skill comparison", f"Learning priorities ({len(recs)})", "Strengths", "Evidence map",
                "Save & export"])

with tabs[0]:
    df = pd.DataFrame([{
        "Skill": m.skill, "Importance": m.importance.title(), "Status": STATUS_LABEL[m.status],
        "Explanation": m.explanation, "Resume evidence": m.resume_evidence or "", "Category": m.category,
    } for m in result.skill_matches])
    if df.empty:
        st.info("No skills were identified in the job description.")
    else:
        st.dataframe(df, hide_index=True, height=min(600, 38 * len(df) + 40))
    st.caption("✅ named in your resume · 🟢 implied by a more specific skill you have (e.g. PostgreSQL → SQL) · "
               "🟡 a related skill from the same family (e.g. TensorFlow for PyTorch) · ❌ not found.")

with tabs[1]:
    if not recs:
        st.success("No skill gaps against this job description.", icon=":material/celebration:")
    else:
        top = st.columns([3, 1])
        top[0].markdown("Ordered by priority: required-missing → required-partial → preferred-missing → "
                        "preferred-partial. Suggestions are informational starting points.")
        if top[1].button("Add all to learning plan", icon=":material/playlist_add:"):
            n = storage.add_learning_items(recs, analysis_id=st.session_state.get("saved_analysis_id"))
            st.toast(f"Added {n} new item(s) to your learning plan (existing items kept).", icon="✅")
        for i, r in enumerate(recs, 1):
            with st.container(border=True):
                head = st.columns([4, 2])
                head[0].markdown(f"**{i}. {r.skill}** · _{r.category}_")
                color = {1: "red", 2: "orange", 3: "blue", 4: "gray"}[r.tier]
                with head[1]:
                    st.badge(r.tier_label, color=color)
                st.markdown(r.reason)
                st.markdown("**Focus topics:** " + " · ".join(r.topics))
                st.markdown(f"**Portfolio project idea:** {r.project_idea}")
                if r.resources:
                    st.markdown("**Resources:** " + " · ".join(
                        f"[{x['title']}]({x['url']})" if x.get("url") else x["title"] for x in r.resources))
                if r.generic:
                    st.caption("General guidance for this category - no skill-specific entry yet.")

with tabs[2]:
    st_list = strengths(result)
    if st_list:
        for m in st_list:
            ev = f' - "{m.resume_evidence}"' if m.resume_evidence else ""
            st.markdown(f"- **{m.skill}** ({m.importance}, {m.status}){ev}")
    else:
        st.info("None of the job's listed skills were found.")
    if result.additional_skills:
        st.markdown("**Additional skills you have that this job description doesn't mention:** "
                    + ", ".join(result.additional_skills))

with tabs[3]:
    if not result.evidence:
        st.info("No requirement lines were available for the evidence map.")
    else:
        thr = EVIDENCE_MIN_SIMILARITY[result.backend]
        ev = pd.DataFrame([{"Job requirement": e.requirement, "Closest resume line": e.resume_line or "-",
                            "Similarity": e.similarity, "Supported": "✅" if e.supported else "⚠️"}
                           for e in result.evidence])
        n_sup = sum(e.supported for e in result.evidence)
        st.markdown(f"**{n_sup} of {len(result.evidence)}** job-description lines have a resume line with "
                    f"similarity ≥ {thr} ({result.backend_label}).")
        st.dataframe(ev, hide_index=True, column_config={
            "Similarity": st.column_config.ProgressColumn("Similarity", min_value=0.0, max_value=1.0, format="%.2f")})
        st.caption("Lines marked ⚠️ have no close counterpart in your resume. If you genuinely have that experience, "
                   "consider describing it explicitly. Never add experience you don't have.")

with tabs[4]:
    st.markdown("##### Save this analysis")
    st.caption("Saves the score breakdown, skill comparison and job description to the local database. Your resume "
               "text, name and contact details are **not** saved. You can delete saved data at any time on the "
               "Career Dashboard.")
    saved_id = st.session_state.get("saved_analysis_id")
    label = st.text_input("Label (optional)", value=result.job_title or "", key="save_label")
    if saved_id:
        st.success(f"Saved as analysis #{saved_id}.", icon=":material/save:")
    elif st.button("Save analysis", type="primary", icon=":material/save:"):
        st.session_state["saved_analysis_id"] = storage.save_analysis(profile, jd, result, label=label or None)
        st.rerun()
    st.markdown("##### Career readiness report")
    md = build_markdown_report(profile, jd, result, recs)
    col1, col2 = st.columns(2)
    col1.download_button("Download report (Markdown)", md, file_name="career_readiness_report.md",
                         mime="text/markdown", icon=":material/download:")
    try:
        pdf = build_pdf_report(profile, jd, result, recs)
        col2.download_button("Download report (PDF)", pdf, file_name="career_readiness_report.pdf",
                             mime="application/pdf", icon=":material/picture_as_pdf:")
    except Exception as exc:  # noqa: BLE001 - keep the page usable if PDF rendering fails
        col2.warning(f"PDF export failed ({exc}); the Markdown report is available.")
    with st.expander("Preview report"):
        st.markdown(md)
