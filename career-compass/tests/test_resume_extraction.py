import json

from career_compass.resume_extraction import ResumeProfile, extract_profile
from career_compass.taxonomy import CUSTOM_CATEGORY

from .conftest import REF_DATE, SAMPLE_RESUME


def make():
    return extract_profile(SAMPLE_RESUME, today=REF_DATE)


def test_contact_and_name():
    p = make()
    assert p.name == "Jane Example"
    assert p.contact["email"] == "jane.example@example.com"
    assert p.contact["phone"].startswith("+1 555")
    assert "linkedin.com/in/jane-example" in p.contact["linkedin"]


def test_sections_detected():
    p = make()
    for s in ("summary", "experience", "education", "skills", "certifications"):
        assert s in p.sections


def test_experience_years_from_dates():
    p = make()
    # Mar 2022 - Dec 2023 (21 months) + Jan 2024 - Nov 2026 (34 months)
    assert p.years_experience == round(55 / 12, 1)
    assert "date ranges" in p.years_method
    assert p.stated_years == 3
    assert len(p.experience) == 2 and p.experience[0].open_ended


def test_education():
    p = make()
    assert p.highest_education_level == 2
    assert p.fields_of_study == ["Economics"]
    assert p.education[0].year == 2021


def test_skills_with_sections_and_evidence():
    p = make()
    for s in ("Power BI", "SQL", "PostgreSQL", "A/B Testing", "Pandas", "Excel", "Python", "Tableau", "Dashboards"):
        assert s in p.skills, s
    assert p.skills["Power BI"].demonstrated
    assert not p.skills["Tableau"].demonstrated            # only in the skills list
    assert "Postgres" in p.skills["PostgreSQL"].evidence[0]


def test_certifications():
    p = make()
    assert any("Power BI Data Analyst" in c for c in p.certifications)


def test_set_skills_resolves_aliases_and_keeps_custom():
    p = make()
    p.set_skills(["sklearn", "Python", "Salesforce"])
    assert set(p.skills) == {"scikit-learn", "Python", "Salesforce"}
    assert p.skills["Python"].source == "extracted"
    assert p.skills["scikit-learn"].source == "user"
    assert p.skills["Salesforce"].category == CUSTOM_CATEGORY


def test_roundtrip_serialisation():
    p = make()
    d = json.loads(json.dumps(p.to_dict()))
    q = ResumeProfile.from_dict(d)
    assert q.skills.keys() == p.skills.keys()
    assert q.years_experience == p.years_experience
    assert q.highest_education_label == "Bachelor's"


def test_no_dates_falls_back_to_stated_years():
    p = extract_profile("Summary\nSoftware engineer with 6+ years of experience in Java.\nSkills\nJava, Spring Boot",
                        today=REF_DATE)
    assert p.years_experience == 6
    assert "stated" in p.years_method


def test_inline_header_does_not_swallow_following_lines():
    text = ("Experience\nEngineer | Acme | Jan 2020 - Jan 2022\nTools: Docker, Git\n"
            "- Deployed services with Kubernetes\nEducation\nBSc in Physics, 2019")
    p = extract_profile(text, today=REF_DATE)
    assert "Kubernetes" in p.sections["experience"]
    assert "Docker" in p.sections["skills"]


def test_synthetic_resume(resume_dir):
    text = (resume_dir / "R06_data_engineer_mid.txt").read_text(encoding="utf-8")
    p = extract_profile(text, today=REF_DATE)
    assert p.years_experience and p.years_experience > 3
    assert {"Apache Spark", "Airflow", "SQL"} <= set(p.skills)
