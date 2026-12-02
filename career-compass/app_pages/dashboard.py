import json

import pandas as pd
import streamlit as st

from career_compass import storage
from career_compass.ui import charts, components, state

st.title(":material/dashboard: Career Dashboard")
st.caption("Your skill profile, saved analyses and learning plan. Saved data lives only in a local SQLite file.")
components.workflow_steps("plan")

tab_profile, tab_history, tab_plan, tab_data = st.tabs(
    ["Skill profile", "Saved analyses", "Learning plan", "Your data"])

# --------------------------------------------------------------------------- profile
with tab_profile:
    profile = state.get_profile()
    if profile is None or not state.profile_confirmed():
        state.require_profile("dash_profile")
    else:
        rows = pd.DataFrame([{"skill": s.name, "category": s.category,
                              "evidence": "Demonstrated in experience/projects" if s.demonstrated else "Listed only"}
                             for s in profile.skills.values()])
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Skills", len(rows))
        m2.metric("Categories", rows["category"].nunique() if len(rows) else 0)
        demonstrated = int((rows["evidence"] != "Listed only").sum()) if len(rows) else 0
        m3.metric("Demonstrated", f"{demonstrated}/{len(rows)}")
        m4.metric("Experience", f"{profile.years_experience:g} yrs" if profile.years_experience else "-")
        if len(rows):
            left, right = st.columns([3, 2])
            with left:
                st.plotly_chart(charts.skills_by_category(rows))
            with right:
                listed_only = rows[rows["evidence"] == "Listed only"]["skill"].tolist()
                st.markdown("##### Listed but not demonstrated")
                if listed_only:
                    st.caption("These skills appear only in a skills list. Showing them in an experience or project "
                               "bullet gives stronger evidence.")
                    st.write(", ".join(sorted(listed_only, key=str.lower)))
                else:
                    st.caption("Every skill is backed by an experience or project description.")

# --------------------------------------------------------------------------- history
with tab_history:
    analyses = storage.list_analyses()
    if not analyses:
        st.info("No saved analyses yet. Run a match and click **Save analysis** - your history will appear here.",
                icon=":material/history:")
        if st.button("Go to Job Match", type="primary", icon=":material/fact_check:", key="hist_go"):
            st.switch_page("app_pages/job_match.py")
    else:
        df = pd.DataFrame(analyses)
        df["created_at"] = pd.to_datetime(df["created_at"])
        df["job_title"] = df["job_title"].fillna("untitled")
        st.plotly_chart(charts.score_history(df))
        st.dataframe(df.rename(columns={"id": "ID", "created_at": "Saved (UTC)", "label": "Label",
                                        "job_title": "Job", "score": "Score", "band": "Band",
                                        "backend": "Similarity method"}), hide_index=True)
        pick = st.selectbox("Open a saved analysis", [a["id"] for a in analyses],
                            format_func=lambda i: next(f"#{a['id']} - {a['label'] or a['job_title']} ({a['score']:.0f})"
                                                       for a in analyses if a["id"] == i))
        detail = storage.get_analysis(pick)
        if detail:
            res = detail["result"]
            st.markdown(f"**{detail['job_title'] or 'untitled'}** - score **{detail['score']:.0f}** ({detail['band']})")
            st.dataframe(pd.DataFrame([{"Component": c["label"],
                                        "Value": None if c["value"] is None else round(c["value"], 1),
                                        "Weight used": f"{c['weight']:.0%}" if c["value"] is not None else "excluded",
                                        "Explanation": c["explanation"]} for c in res["components"]]),
                         hide_index=True)
            missing = [m["skill"] for m in res["skill_matches"] if m["status"] == "missing"]
            st.markdown("**Missing skills at the time:** " + (", ".join(missing) or "none"))
            if st.button("Delete this analysis", icon=":material/delete:", key=f"del_{pick}"):
                storage.delete_analysis(pick)
                st.toast(f"Deleted analysis #{pick}.")
                st.rerun()

# --------------------------------------------------------------------------- learning plan
with tab_plan:
    items = storage.list_learning_items()
    if not items:
        st.info("Your learning plan is empty. Find your skill gaps on the Job Match page, then click "
                "**Add all to learning plan**.", icon=":material/school:")
        if st.button("Find my skill gaps", type="primary", icon=":material/travel_explore:", key="plan_go"):
            st.switch_page("app_pages/job_match.py")
    else:
        plan = pd.DataFrame(items)
        done = int((plan["status"] == "Done").sum())
        in_progress = int((plan["status"] == "In progress").sum())
        st.progress(done / len(plan), text=f"{done} of {len(plan)} done · {in_progress} in progress")
        edit = plan[["id", "skill", "category", "tier_label", "status", "notes"]].copy()
        edit["delete"] = False
        edited = st.data_editor(
            edit, hide_index=True, key="plan_editor", disabled=["id", "skill", "category", "tier_label"],
            column_config={
                "id": None,
                "skill": "Skill", "category": "Category", "tier_label": "Priority",
                "status": st.column_config.SelectboxColumn("Status", options=storage.LEARNING_STATUSES, required=True),
                "notes": st.column_config.TextColumn("Notes", max_chars=300),
                "delete": st.column_config.CheckboxColumn("Remove"),
            })
        if st.button("Save changes", type="primary", icon=":material/save:"):
            for orig, new in zip(edit.to_dict("records"), edited.to_dict("records")):
                if new["delete"]:
                    storage.delete_learning_item(int(new["id"]))
                    continue
                if new["status"] != orig["status"] or (new["notes"] or "") != (orig["notes"] or ""):
                    storage.update_learning_item(int(new["id"]), status=new["status"], notes=new["notes"] or "")
            st.toast("Learning plan updated.", icon="✅")
            st.rerun()
        by_cat = plan.groupby(["category", "status"]).size().unstack(fill_value=0)
        st.markdown("##### Plan by category")
        st.dataframe(by_cat)

# --------------------------------------------------------------------------- data controls
with tab_data:
    st.markdown("##### What is stored")
    st.markdown(
        "- **Saved analyses:** score breakdown, skill comparison, job description text, skill names, years of "
        "experience and education level.\n"
        "- **Learning plan:** skill, priority, status and your notes.\n"
        "- **Never stored:** resume text (including snippets quoted from it), uploaded files, your name or contact "
        "details.\n\n"
        f"Database location: `{storage.DB_PATH}`")
    export = storage.export_all()
    st.download_button("Export all my data (JSON)", json.dumps(export, indent=2), file_name="career_compass_export.json",
                       mime="application/json", icon=":material/download:")
    st.markdown("##### Delete everything")
    confirm = st.checkbox("I understand this permanently deletes all saved analyses and my learning plan.")
    if st.button("Delete all saved data", type="primary", disabled=not confirm, icon=":material/delete_forever:"):
        storage.delete_all_data()
        state.clear_session()
        st.toast("All saved data deleted.", icon="🗑️")
        st.rerun()
