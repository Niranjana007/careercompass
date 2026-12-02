import pytest

from career_compass.config import SCORE_WEIGHTS
from career_compass.jd_analysis import JDSkill, JobRequirements
from career_compass.matching import MatchResult, compute_match, rescale_similarity
from career_compass.resume_extraction import ProfileSkill, ResumeProfile, extract_profile

from .conftest import REF_DATE, SAMPLE_JD, SAMPLE_RESUME


def profile_with(skills, years=None, edu=None, text="resume text"):
    p = ResumeProfile(raw_text=text, years_experience=years, highest_education_level=edu)
    p.skills = {s: ProfileSkill(name=s, category="x", sections=["skills"]) for s in skills}
    return p


def jd_with(required, preferred=(), years=None, edu=None, text="job text"):
    jd = JobRequirements(raw_text=text, min_years=years, education_level=edu)
    for s in required:
        jd.skills[s] = JDSkill(name=s, category="x", importance="required")
    for s in preferred:
        jd.skills[s] = JDSkill(name=s, category="x", importance="preferred")
    return jd


def statuses(result):
    return {m.skill: m.status for m in result.skill_matches}


def test_match_statuses(tfidf):
    p = profile_with(["Python", "PostgreSQL", "TensorFlow"])
    jd = jd_with(["Python", "SQL", "PyTorch", "Kubernetes"])
    r = compute_match(p, jd, backend=tfidf, with_evidence=False)
    assert statuses(r) == {"Python": "matched", "SQL": "inferred", "PyTorch": "partial", "Kubernetes": "missing"}
    by = {m.skill: m for m in r.skill_matches}
    assert by["SQL"].via == "PostgreSQL" and by["PyTorch"].via == "TensorFlow"
    req = next(c for c in r.components if c.key == "required_skills")
    assert req.value == pytest.approx(100 * (1 + 1 + 0.5 + 0) / 4)


def test_custom_skill_matches_case_insensitively(tfidf):
    r = compute_match(profile_with(["salesforce"]), jd_with(["Salesforce"]), backend=tfidf, with_evidence=False)
    assert statuses(r) == {"Salesforce": "matched"}


def test_weights_renormalised_when_components_missing(tfidf):
    r = compute_match(profile_with(["Python"]), jd_with(["Python"]), backend=tfidf, with_evidence=False)
    active = [c for c in r.components if c.value is not None]
    assert {c.key for c in active} == {"required_skills", "text_similarity"}
    assert sum(c.weight for c in active) == pytest.approx(1.0)
    req = next(c for c in active if c.key == "required_skills")
    assert req.weight == pytest.approx(SCORE_WEIGHTS["required_skills"] /
                                       (SCORE_WEIGHTS["required_skills"] + SCORE_WEIGHTS["text_similarity"]))
    assert r.score == pytest.approx(sum(c.contribution for c in active), abs=0.06)
    assert r.notes


def test_experience_component(tfidf):
    jd = jd_with(["Python"], years=4)
    half = compute_match(profile_with(["Python"], years=2), jd, backend=tfidf, with_evidence=False)
    more = compute_match(profile_with(["Python"], years=10), jd, backend=tfidf, with_evidence=False)
    none = compute_match(profile_with(["Python"]), jd, backend=tfidf, with_evidence=False)
    val = lambda r: next(c.value for c in r.components if c.key == "experience")  # noqa: E731
    assert val(half) == 50 and val(more) == 100 and val(none) == 0


@pytest.mark.parametrize("have,need,expected", [(3, 2, 100), (2, 2, 100), (1, 2, 50), (1, 3, 0), (None, 2, 0)])
def test_education_component(tfidf, have, need, expected):
    r = compute_match(profile_with(["Python"], edu=have), jd_with(["Python"], edu=need), backend=tfidf,
                      with_evidence=False)
    assert next(c.value for c in r.components if c.key == "education") == expected


def test_rescale_similarity_clips():
    assert rescale_similarity(-1, "tfidf") == 0
    assert rescale_similarity(5, "tfidf") == 100


def test_real_texts_end_to_end(tfidf):
    p = extract_profile(SAMPLE_RESUME, today=REF_DATE)
    from career_compass.jd_analysis import analyze_job_description
    jd = analyze_job_description(SAMPLE_JD)
    r = compute_match(p, jd, backend=tfidf)
    assert 0 <= r.score <= 100
    assert r.band
    assert r.evidence and all(0 <= e.similarity <= 1.0001 for e in r.evidence)
    assert "Kubernetes" not in r.additional_skills or "Kubernetes" in p.skills
    assert MatchResult.from_dict(r.to_dict()).score == r.score


def test_better_profile_scores_higher(tfidf):
    jd = jd_with(["Python", "SQL", "Airflow"], ["dbt"], years=3, edu=2, text="python sql airflow dbt pipelines")
    strong = profile_with(["Python", "SQL", "Airflow", "dbt"], years=4, edu=2, text="python sql airflow dbt pipelines")
    weak = profile_with(["Excel"], years=1, edu=1, text="excel reports")
    assert compute_match(strong, jd, backend=tfidf).score > compute_match(weak, jd, backend=tfidf).score + 40


def test_deterministic(tfidf):
    p = extract_profile(SAMPLE_RESUME, today=REF_DATE)
    from career_compass.jd_analysis import analyze_job_description
    jd = analyze_job_description(SAMPLE_JD)
    assert compute_match(p, jd, backend=tfidf).score == compute_match(p, jd, backend=tfidf).score
