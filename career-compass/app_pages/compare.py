import pandas as pd
import streamlit as st

from career_compass.jd_analysis import analyze_job_description
from career_compass.matching import compute_match
from career_compass.parsing import ParsingError, extract_text
from career_compass.ui import charts, state

st.title(":material/compare_arrows: Role Comparison")
st.caption("Compare your confirmed profile against several job descriptions at once to see which roles fit best "
           "and which gaps recur across them.")

profile = state.require_profile("compare")
if profile is None:
    st.stop()
tax = state.taxonomy()

samples = state.sample_files("jd")
c1, c2 = st.columns(2)
with c1:
    chosen = st.multiselect("Synthetic sample job descriptions", samples, format_func=state.pretty_sample_name,
                            default=[s for s in samples if s.endswith("_mid.txt")][:8],
                            help=state.SYNTHETIC_BADGE)
with c2:
    uploads = st.file_uploader("…and/or upload your own job descriptions", type=["pdf", "docx", "txt", "md"],
                               accept_multiple_files=True)
include_current = state.get_jd() is not None and st.checkbox(
    f"Include the job from Job Match ({state.get_jd().title or 'untitled'})", value=True)

b1, b2, _ = st.columns([1, 2, 2])
run = b1.button("Compare", type="primary", icon=":material/play_arrow:", width="stretch")
quick = b2.button("Quick compare: all 8 sample roles", icon=":material/bolt:", width="stretch",
                  help="Scores your profile against one fictional job description for each of the 8 roles.")
if quick:
    chosen = [s for s in samples if s.endswith("_mid.txt")]
    uploads, include_current = [], False
if not (run or quick):
    if "comparison" not in st.session_state:
        st.info("Pick some job descriptions above and click **Compare** - or use **Quick compare** to see how "
                "you fit 8 different roles in one click.", icon=":material/touch_app:")
        st.stop()
else:
    jobs = []
    for name in chosen:
        jobs.append((state.pretty_sample_name(name) + " (synthetic)", analyze_job_description(
            state.read_sample("jd", name), taxonomy=tax)))
    for up in uploads or []:
        try:
            jobs.append((up.name, analyze_job_description(extract_text(up.getvalue(), up.name), taxonomy=tax)))
        except ParsingError as exc:
            st.error(f"{up.name}: {exc}")
    if include_current:
        jobs.append(((state.get_jd().title or "Current job") + " (current)", state.get_jd()))
    if not jobs:
        st.warning("Select or upload at least one job description.")
        st.stop()
    backend = state.backend()
    results = []
    prog = st.progress(0.0, text="Scoring…")
    for i, (label, jd) in enumerate(jobs):
        results.append((label, jd, compute_match(profile, jd, backend=backend, taxonomy=tax, with_evidence=False)))
        prog.progress((i + 1) / len(jobs), text=f"Scored {i + 1}/{len(jobs)}")
    prog.empty()
    st.session_state["comparison"] = results

results = st.session_state["comparison"]
st.caption("Uploaded job descriptions are analysed automatically without the manual review step, so "
           "required/preferred classification may be less accurate than on the Job Match page.")

summary = pd.DataFrame([{
    "Job": label, "Score": r.score, "Band": r.band,
    **{c.label: (None if c.value is None else round(c.value)) for c in r.components},
    "Missing required": ", ".join(m.skill for m in r.matches_by_status("missing", "required")),
} for label, _, r in results])
st.plotly_chart(charts.comparison_bars(summary[["Job", "Score", "Band"]]))
st.dataframe(summary.sort_values("Score", ascending=False), hide_index=True)

# Coverage heatmap: skills requested across the jobs
records = {}
for label, _, r in results:
    for m in r.skill_matches:
        records.setdefault(m.skill, {})[label] = m.credit
matrix = pd.DataFrame(records).T
if not matrix.empty:
    freq = matrix.notna().sum(axis=1)
    matrix = matrix.loc[freq.sort_values(ascending=False).index[:30]]
    st.plotly_chart(charts.coverage_heatmap(matrix))

# Recurring gaps
gap_rows = {}
for label, _, r in results:
    for m in r.skill_matches:
        if m.status in ("missing", "partial"):
            g = gap_rows.setdefault(m.skill, {"Skill": m.skill, "Category": m.category, "Required in": 0,
                                              "Preferred in": 0, "Partial (related skill)": m.via or ""})
            g["Required in" if m.importance == "required" else "Preferred in"] += 1
if gap_rows:
    gaps = pd.DataFrame(gap_rows.values())
    gaps["Jobs affected"] = gaps["Required in"] + gaps["Preferred in"]
    gaps = gaps.sort_values(["Required in", "Jobs affected"], ascending=False)
    st.markdown("##### Recurring gaps across the selected jobs")
    st.caption("Skills you lack (or only have a related version of) ranked by how many selected jobs require them - "
               "a good shortlist for what to learn next if you're targeting several of these roles.")
    st.dataframe(gaps, hide_index=True)
