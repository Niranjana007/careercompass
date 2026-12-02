import sqlite3

import pytest

from career_compass import storage
from career_compass.jd_analysis import analyze_job_description
from career_compass.matching import compute_match
from career_compass.recommendations import prioritised_gaps, recommend, strengths
from career_compass.report import DISCLAIMER, build_markdown_report, build_pdf_report
from career_compass.resume_extraction import extract_profile

from .conftest import REF_DATE, SAMPLE_JD, SAMPLE_RESUME


@pytest.fixture
def analysis(tfidf):
    profile = extract_profile(SAMPLE_RESUME, today=REF_DATE)
    # Remove Python (and Pandas, which implies Python) to create a required-missing gap,
    # and Power BI (keeping Tableau) to create a required-partial gap.
    profile.set_skills([s for s in profile.skills if s not in ("Power BI", "Python", "Pandas")] + ["Tableau"])
    jd = analyze_job_description(SAMPLE_JD)
    result = compute_match(profile, jd, backend=tfidf)
    return profile, jd, result, recommend(result)


# ---------------------------------------------------------------- recommendations
def test_priority_order(analysis):
    _, _, result, recs = analysis
    tiers = [r.tier for r in recs]
    assert tiers == sorted(tiers)
    by = {r.skill: r for r in recs}
    assert by["Python"].tier == 1                       # required, missing
    assert by["Power BI"].tier == 2 and by["Power BI"].builds_on == "Tableau"   # required, partial
    assert by["dbt"].tier == 3                          # preferred, missing
    assert all(r.topics and r.project_idea for r in recs)
    assert len(prioritised_gaps(result)) == len(recs)


def test_strengths_exclude_gaps(analysis):
    _, _, result, _ = analysis
    assert all(m.status in ("matched", "inferred") for m in strengths(result))


def test_generic_fallback_for_unknown_skill(tfidf):
    from career_compass.jd_analysis import JDSkill, JobRequirements
    from career_compass.resume_extraction import ResumeProfile
    jd = JobRequirements(raw_text="x")
    jd.skills["Salesforce"] = JDSkill(name="Salesforce", category="Other / Custom", importance="required")
    recs = recommend(compute_match(ResumeProfile(raw_text="y"), jd, backend=tfidf, with_evidence=False))
    assert recs[0].generic and recs[0].topics


# ----------------------------------------------------------------------- storage
def test_save_list_get_delete(analysis, db):
    profile, jd, result, _ = analysis
    aid = storage.save_analysis(profile, jd, result, label="first", db_path=db)
    rows = storage.list_analyses(db_path=db)
    assert rows[0]["id"] == aid and rows[0]["label"] == "first"
    got = storage.get_analysis(aid, db_path=db)
    assert got["result"]["score"] == result.score
    assert "raw_text" not in got["profile"]
    storage.delete_analysis(aid, db_path=db)
    assert storage.list_analyses(db_path=db) == []


def test_no_resume_text_or_contact_details_persisted(analysis, db):
    profile, jd, result, _ = analysis
    storage.save_analysis(profile, jd, result, db_path=db)
    blob = db.read_bytes().decode("utf-8", errors="ignore")
    assert "jane.example@example.com" not in blob
    assert "Jane Example" not in blob
    assert "turning data into decisions" not in blob       # a phrase only in the resume text


def test_redact():
    text = "Contact me at a.b@example.com or +44 20 7946 0958, github.com/someone. Worked 2019 - 2022."
    out = storage.redact(text)
    assert "[email]" in out and "[phone]" in out and "[profile-url]" in out
    assert "2019 - 2022" in out


def test_learning_plan_lifecycle(analysis, db):
    *_, recs = analysis
    assert storage.add_learning_items(recs, db_path=db) == len(recs)
    assert storage.add_learning_items(recs, db_path=db) == 0          # no duplicates
    items = storage.list_learning_items(db_path=db)
    storage.update_learning_item(items[0]["id"], status="Done", notes="finished course", db_path=db)
    updated = {i["id"]: i for i in storage.list_learning_items(db_path=db)}[items[0]["id"]]
    assert updated["status"] == "Done" and updated["notes"] == "finished course"
    with pytest.raises(ValueError):
        storage.update_learning_item(items[0]["id"], status="Nearly", db_path=db)
    storage.delete_learning_item(items[0]["id"], db_path=db)
    assert len(storage.list_learning_items(db_path=db)) == len(recs) - 1


def test_deleting_analysis_keeps_learning_items(analysis, db):
    profile, jd, result, recs = analysis
    aid = storage.save_analysis(profile, jd, result, db_path=db)
    storage.add_learning_items(recs, analysis_id=aid, db_path=db)
    storage.delete_analysis(aid, db_path=db)
    items = storage.list_learning_items(db_path=db)
    assert items and all(i["analysis_id"] is None for i in items)


def test_export_and_delete_all(analysis, db):
    profile, jd, result, recs = analysis
    storage.save_analysis(profile, jd, result, db_path=db)
    storage.add_learning_items(recs, db_path=db)
    exported = storage.export_all(db_path=db)
    assert len(exported["analyses"]) == 1 and exported["learning_items"]
    storage.delete_all_data(db_path=db)
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT COUNT(*) FROM analyses").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM learning_items").fetchone()[0] == 0


# ------------------------------------------------------------------------ report
def test_markdown_report(analysis):
    md = build_markdown_report(*analysis)
    assert md.startswith("# Career Readiness Report")
    assert DISCLAIMER in md
    assert "jane.example@example.com" not in md and "+1 555" not in md
    assert "## Learning priorities" in md and "Python" in md


def test_pdf_report(analysis):
    pdf = build_pdf_report(*analysis)
    assert pdf[:4] == b"%PDF" and len(pdf) > 2000
