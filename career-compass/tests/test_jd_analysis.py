import json

from career_compass.jd_analysis import JobRequirements, analyze_job_description

from .conftest import SAMPLE_JD


def test_required_and_preferred_from_sections():
    jd = analyze_job_description(SAMPLE_JD)
    assert jd.title == "Senior Data Analyst"
    assert set(jd.required_skills) >= {"SQL", "Power BI", "Python", "Dashboards", "Stakeholder Management"}
    assert set(jd.preferred_skills) == {"dbt", "Looker"}


def test_about_section_ignored_and_degree_line_skipped():
    jd = analyze_job_description(SAMPLE_JD)
    assert "Kubernetes" not in jd.skills          # only mentioned in "About us"
    assert "Statistics" not in jd.skills          # field of study on the degree line


def test_experience_and_education():
    jd = analyze_job_description(SAMPLE_JD)
    assert jd.min_years == 4
    assert jd.education_level == 2
    assert jd.fields_of_study == ["Statistics", "Economics"]


def test_preferred_cue_inside_requirements_section():
    text = "Requirements\n- Python and SQL\n- Experience with Spark is a plus\n- Familiarity with Docker"
    jd = analyze_job_description(text)
    assert jd.skills["Python"].importance == "required"
    assert jd.skills["Apache Spark"].importance == "preferred"
    assert jd.skills["Docker"].importance == "preferred"


def test_required_wins_when_skill_appears_in_both():
    text = "Requirements\n- Strong Python\nNice to have\n- Python packaging experience"
    assert analyze_job_description(text).skills["Python"].importance == "required"


def test_no_sections_everything_required_and_years_found():
    text = "We need someone with 5+ years of experience using Python, Airflow and AWS to build pipelines."
    jd = analyze_job_description(text)
    assert jd.sections_found == []
    assert set(jd.required_skills) >= {"Python", "Airflow", "AWS"}
    assert jd.min_years == 5
    assert jd.requirement_lines


def test_lowest_degree_is_requirement_and_flexibility():
    text = "Requirements\n- Bachelor's or Master's degree in Computer Science, or equivalent experience"
    jd = analyze_job_description(text)
    assert jd.education_level == 2 and jd.education_flexible


def test_set_skills_and_roundtrip():
    jd = analyze_job_description(SAMPLE_JD)
    jd.set_skills(["SQL", "pyspark"], ["Looker", "SQL"])
    assert jd.required_skills == ["SQL", "PySpark"]
    assert jd.preferred_skills == ["Looker"]
    again = JobRequirements.from_dict(json.loads(json.dumps(jd.to_dict())))
    assert again.required_skills == jd.required_skills


def test_synthetic_jd(jd_dir):
    jd = analyze_job_description((jd_dir / "JD07_data_engineer_mid.txt").read_text(encoding="utf-8"))
    assert {"Python", "SQL", "ETL"} <= set(jd.required_skills)
    assert jd.min_years and jd.education_level == 2
