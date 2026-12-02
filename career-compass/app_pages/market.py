import pandas as pd
import streamlit as st

from career_compass import market
from career_compass.config import SYNTHETIC_POSTINGS_CSV
from career_compass.ui import charts, state

st.title(":material/trending_up: Skill Market Trends")


@st.cache_data(show_spinner="Extracting skills from postings…")
def _analyse(csv_bytes: bytes | None):
    if csv_bytes is None:
        df = market.load_postings(SYNTHETIC_POSTINGS_CSV)
    else:
        import io
        df = market.validate_postings(pd.read_csv(io.BytesIO(csv_bytes)))
    long = market.extract_posting_skills(df)
    return df, long


@st.cache_data(show_spinner="Clustering postings…")
def _clusters(csv_bytes: bytes | None):
    df, long = _analyse(csv_bytes)
    out = market.cluster_postings(df, long)
    out["labels"] = out["labels"].to_dict()
    return out


with st.expander("Data source", expanded=False):
    up = st.file_uploader("Upload your own postings CSV (optional)", type=["csv"],
                          help="Required columns: posting_id, posted_date, role, description. Use only data you are "
                               "licensed to analyse.")
csv_bytes = up.getvalue() if up is not None else None

if csv_bytes is None:
    st.warning(
        "**Synthetic data.** The bundled postings are fictional. The trends shown below were *written into the data "
        "generator as assumptions* (e.g. rising demand for LLM skills) - they demonstrate the analysis method and do "
        "**not** describe the real job market. Upload a properly licensed postings file to analyse real data.",
        icon=":material/science:")

try:
    df, long = _analyse(csv_bytes)
except ValueError as exc:
    st.error(str(exc))
    st.stop()

roles = sorted(df["role"].dropna().unique())
c1, c2, c3 = st.columns([2, 1, 1])
role = c1.selectbox("Role", ["All roles", *roles])
role_f = None if role == "All roles" else role
c2.metric("Postings", f"{len(df if role_f is None else df[df['role'] == role_f]):,}")
c3.metric("Period", f"{df['posted_date'].min():%b %Y} - {df['posted_date'].max():%b %Y}")

tab_top, tab_trend, tab_co, tab_cluster = st.tabs(["Most requested skills", "Trends over time", "Skill co-occurrence",
                                                   "Role clusters"])

with tab_top:
    share = market.skill_share(df, long, role=role_f).head(20)
    profile = state.get_profile()
    have = set(profile.skills) if (profile is not None and state.profile_confirmed()) else None
    st.plotly_chart(charts.share_bars(share, highlight=have,
                                      title=f"Top skills - {role} (share of postings mentioning each skill)"))
    if have is not None:
        covered = share[share["skill"].isin(have)]
        st.markdown(f"Dark bars are skills in your confirmed profile: **{len(covered)} of the top {len(share)}**.")
        missing_top = share[~share["skill"].isin(have)]["skill"].head(5).tolist()
        if missing_top:
            st.caption("Most-requested skills you don't list: " + ", ".join(missing_top))
    else:
        st.caption("Confirm a resume profile to highlight the skills you already have.")

with tab_trend:
    tt = market.trend_table(df, long, role=role_f)
    if tt.empty:
        st.info("Not enough months of data for trend estimation.")
    else:
        rising, falling = tt.head(5), tt.tail(5).iloc[::-1]
        default = rising["skill"].head(3).tolist() + falling["skill"].head(2).tolist()
        options = sorted(long["skill"].unique())
        pick = st.multiselect("Skills to plot", options, default=default)
        if pick:
            st.plotly_chart(charts.trend_lines(market.monthly_skill_share(df, long, pick, role=role_f)))
        fmt = {"first_6m_share": "{:.1%}", "last_6m_share": "{:.1%}", "slope_pp_per_year": "{:+.1f}"}
        cols = st.columns(2)
        cols[0].markdown("##### Fastest rising")
        cols[0].dataframe(rising.style.format(fmt), hide_index=True)
        cols[1].markdown("##### Fastest declining")
        cols[1].dataframe(falling.style.format(fmt), hide_index=True)
        st.caption("Slope = least-squares trend of the monthly share, in percentage points per year. Descriptive only "
                   "(no significance test). Trends across *all roles* also reflect changes in the mix of roles "
                   "being advertised - select a role to isolate within-role changes.")

with tab_co:
    top_skills = market.skill_share(df, long, role=role_f).head(14)["skill"].tolist()
    sub_long = long if role_f is None else long[long["role"] == role_f]
    st.plotly_chart(charts.cooccurrence_heatmap(market.cooccurrence(sub_long, top_skills)))
    st.caption("Read across a row: of the postings that mention the row skill, the share that also mention the "
               "column skill. Useful for spotting skills that are usually requested together.")

with tab_cluster:
    st.markdown("Postings are clustered by their binary skill profile with **k-means**; k is chosen by the "
                "silhouette score. Clusters are labelled by their most common skills and roles, which shows whether "
                "skill requirements alone separate the role families.")
    cl = _clusters(csv_bytes)
    left, right = st.columns([2, 3])
    with left:
        st.plotly_chart(charts.silhouette_line(cl["silhouette"], cl["k"]))
        st.caption(f"Best silhouette: {cl['silhouette'][cl['k']]:.3f}. Values around 0.2-0.3 indicate overlapping "
                   "rather than crisply separated clusters - expected, since many skills are shared across roles.")
    with right:
        st.dataframe(pd.DataFrame([{"Cluster": p["cluster"], "Postings": p["size"],
                                    "Dominant roles": ", ".join(p["dominant_roles"]),
                                    "Top skills": ", ".join(p["top_skills"])} for p in cl["profiles"]]),
                     hide_index=True)
