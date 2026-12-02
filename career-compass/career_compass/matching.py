"""Resume-to-job matching and the explainable compatibility score.

The score is a weighted average of up to five components, each on 0-100:

=====================  ======  ===============================================
Component              Weight  How it is computed
=====================  ======  ===============================================
Required skills        0.45    sum(credit) / #required skills
Preferred skills       0.15    sum(credit) / #preferred skills
Experience             0.15    min(1, candidate years / required years)
Education              0.10    1 if level >= required, 0.5 if one below, else 0
Text similarity        0.15    cosine similarity rescaled to 0-100
=====================  ======  ===============================================

Credit per skill: matched 1.0, inferred 1.0, partial 0.5, missing 0.
Components that cannot be computed are dropped and the remaining weights are
renormalised. Full description: docs/SCORING_METHOD.md.

The result is an application-specific *similarity indicator*. It is not a
probability of being shortlisted or hired.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

import numpy as np

from .config import (
    EDUCATION_ONE_LEVEL_BELOW_CREDIT,
    EVIDENCE_MIN_SIMILARITY,
    MATCH_CREDIT,
    SCORE_WEIGHTS,
    SIMILARITY_BOUNDS,
    score_band,
)
from .jd_analysis import JobRequirements
from .resume_extraction import ResumeProfile
from .semantic import get_backend, resume_lines_for_evidence
from .taxonomy import SkillTaxonomy, load_taxonomy
from .textutils import EDUCATION_LEVELS

COMPONENT_LABELS = {
    "required_skills": "Required skills",
    "preferred_skills": "Preferred skills",
    "experience": "Experience",
    "education": "Education",
    "text_similarity": "Overall text similarity",
}


@dataclass
class SkillMatch:
    skill: str
    category: str
    importance: str          # required | preferred
    status: str              # matched | inferred | partial | missing
    credit: float
    via: str | None = None   # resume skill that produced an inferred/partial match
    explanation: str = ""
    resume_evidence: str | None = None
    jd_evidence: str | None = None


@dataclass
class ScoreComponent:
    key: str
    label: str
    value: float | None          # 0-100, None when not applicable
    base_weight: float
    weight: float = 0.0          # renormalised weight actually used
    contribution: float = 0.0    # value * weight
    explanation: str = ""


@dataclass
class EvidenceItem:
    requirement: str
    resume_line: str | None
    similarity: float
    supported: bool


@dataclass
class MatchResult:
    score: float
    band: str
    components: list[ScoreComponent]
    skill_matches: list[SkillMatch]
    additional_skills: list[str]
    evidence: list[EvidenceItem]
    backend: str
    backend_label: str
    raw_similarity: float
    job_title: str | None = None
    notes: list[str] = field(default_factory=list)

    def matches_by_status(self, status: str, importance: str | None = None) -> list[SkillMatch]:
        return [m for m in self.skill_matches
                if m.status == status and (importance is None or m.importance == importance)]

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "MatchResult":
        d = dict(d)
        d["components"] = [ScoreComponent(**c) for c in d["components"]]
        d["skill_matches"] = [SkillMatch(**m) for m in d["skill_matches"]]
        d["evidence"] = [EvidenceItem(**e) for e in d["evidence"]]
        return cls(**d)


# --------------------------------------------------------------------------- #
# Skill matching
# --------------------------------------------------------------------------- #
def match_skills(profile: ResumeProfile, jd: JobRequirements, taxonomy: SkillTaxonomy) -> list[SkillMatch]:
    candidate = set(profile.skills)
    candidate_lower = {s.lower(): s for s in candidate}
    implied = taxonomy.implied_closure(candidate)
    results: list[SkillMatch] = []
    for name, jd_skill in jd.skills.items():
        base = dict(skill=name, category=jd_skill.category, importance=jd_skill.importance,
                    jd_evidence=jd_skill.evidence[0] if jd_skill.evidence else None)
        if name in candidate or name.lower() in candidate_lower:
            own = profile.skills.get(name) or profile.skills[candidate_lower[name.lower()]]
            where = ", ".join(own.sections) if own.sections else "added by you"
            results.append(SkillMatch(**base, status="matched", credit=MATCH_CREDIT["matched"],
                                      explanation=f"Found in resume ({where}).",
                                      resume_evidence=own.evidence[0] if own.evidence else None))
            continue
        if name in implied:
            src = implied[name]
            src_skill = profile.skills.get(src)
            results.append(SkillMatch(**base, status="inferred", credit=MATCH_CREDIT["inferred"], via=src,
                                      explanation=f"Not named directly; implied by '{src}'.",
                                      resume_evidence=src_skill.evidence[0] if src_skill and src_skill.evidence else None))
            continue
        subs = taxonomy.substitutes(name)
        available = [s for s in subs if s in candidate] or [s for s in subs if s in implied]
        if available:
            # Prefer the related skill with the strongest resume evidence (most mentions).
            via = sorted(available, key=lambda s: (-(profile.skills[s].mentions if s in profile.skills else 0), s))[0]
            group = taxonomy.shared_group_label(name, via) or "related skills"
            via_skill = profile.skills.get(via)
            results.append(SkillMatch(**base, status="partial", credit=MATCH_CREDIT["partial"], via=via,
                                      explanation=f"Related experience: '{via}' (same group: {group}).",
                                      resume_evidence=via_skill.evidence[0] if via_skill and via_skill.evidence else None))
            continue
        results.append(SkillMatch(**base, status="missing", credit=MATCH_CREDIT["missing"],
                                  explanation="Not found in resume."))
    order = {"required": 0, "preferred": 1}
    status_order = {"missing": 0, "partial": 1, "inferred": 2, "matched": 3}
    results.sort(key=lambda m: (order[m.importance], status_order[m.status], m.skill.lower()))
    return results


# --------------------------------------------------------------------------- #
# Components
# --------------------------------------------------------------------------- #
def _skill_component(matches: list[SkillMatch], importance: str) -> tuple[float | None, str]:
    subset = [m for m in matches if m.importance == importance]
    if not subset:
        return None, f"No {importance} skills identified in the job description."
    credit = sum(m.credit for m in subset)
    counts = {s: sum(1 for m in subset if m.status == s) for s in ("matched", "inferred", "partial", "missing")}
    expl = (f"{credit:g} of {len(subset)} credit points: {counts['matched']} matched, {counts['inferred']} inferred, "
            f"{counts['partial']} partial (x0.5), {counts['missing']} missing.")
    return 100.0 * credit / len(subset), expl


def _experience_component(profile: ResumeProfile, jd: JobRequirements) -> tuple[float | None, str]:
    if not jd.min_years:
        return None, "The job description does not state a years-of-experience requirement."
    years = profile.years_experience or 0.0
    value = 100.0 * min(1.0, years / jd.min_years)
    if not profile.years_experience:
        return value, (f"Requires {jd.min_years:g}+ years; no experience duration detected in the resume "
                       "(verify the dates in your experience section).")
    return value, f"Requires {jd.min_years:g}+ years; resume shows about {years:g} years ({profile.years_method})."


def _education_component(profile: ResumeProfile, jd: JobRequirements) -> tuple[float | None, str]:
    if not jd.education_level:
        return None, "The job description does not state a degree requirement."
    req = EDUCATION_LEVELS[jd.education_level]
    if not profile.highest_education_level:
        return 0.0, f"Requires {req} degree; no degree detected in the resume."
    have = EDUCATION_LEVELS[profile.highest_education_level]
    if profile.highest_education_level >= jd.education_level:
        return 100.0, f"Requires {req}; resume shows {have}."
    if profile.highest_education_level == jd.education_level - 1:
        note = " The JD accepts equivalent experience." if jd.education_flexible else ""
        return 100.0 * EDUCATION_ONE_LEVEL_BELOW_CREDIT, f"Requires {req}; resume shows {have} (one level below).{note}"
    return 0.0, f"Requires {req}; resume shows {have}."


def rescale_similarity(raw: float, backend_name: str) -> float:
    lo, hi = SIMILARITY_BOUNDS[backend_name]
    return float(np.clip((raw - lo) / (hi - lo), 0.0, 1.0) * 100.0)


def build_evidence(profile: ResumeProfile, jd: JobRequirements, backend) -> list[EvidenceItem]:
    reqs = jd.requirement_lines
    lines = resume_lines_for_evidence(profile.raw_text)
    if not reqs or not lines:
        return []
    sims = backend.pairwise(reqs, lines)
    threshold = EVIDENCE_MIN_SIMILARITY[backend.name]
    items = []
    for i, req in enumerate(reqs):
        j = int(np.argmax(sims[i]))
        s = float(sims[i, j])
        items.append(EvidenceItem(requirement=req, resume_line=lines[j] if s >= threshold else None,
                                  similarity=round(s, 3), supported=s >= threshold))
    return items


# --------------------------------------------------------------------------- #
# Public API
# --------------------------------------------------------------------------- #
def compute_match(profile: ResumeProfile, jd: JobRequirements, backend=None,
                  taxonomy: SkillTaxonomy | None = None, with_evidence: bool = True) -> MatchResult:
    taxonomy = taxonomy or load_taxonomy()
    backend = backend or get_backend()
    matches = match_skills(profile, jd, taxonomy)

    raw_sim = backend.similarity(profile.raw_text, jd.raw_text) if profile.raw_text and jd.raw_text else 0.0
    sim_value = rescale_similarity(raw_sim, backend.name)

    values = {
        "required_skills": _skill_component(matches, "required"),
        "preferred_skills": _skill_component(matches, "preferred"),
        "experience": _experience_component(profile, jd),
        "education": _education_component(profile, jd),
        "text_similarity": (sim_value, f"Raw cosine similarity {raw_sim:.3f} using {backend.label}, "
                                       f"rescaled between bounds {SIMILARITY_BOUNDS[backend.name]}."),
    }
    components = [ScoreComponent(key=k, label=COMPONENT_LABELS[k], value=v, base_weight=SCORE_WEIGHTS[k],
                                 explanation=e) for k, (v, e) in values.items()]
    active_weight = sum(c.base_weight for c in components if c.value is not None)
    score = 0.0
    for c in components:
        if c.value is None:
            continue
        c.weight = c.base_weight / active_weight
        c.contribution = c.value * c.weight
        score += c.contribution

    notes = []
    dropped = [c.label for c in components if c.value is None]
    if dropped:
        notes.append(f"Not applicable and excluded (weights renormalised): {', '.join(dropped)}.")
    if not jd.skills:
        notes.append("No skills were identified in the job description; the score relies on other components.")

    candidate = set(profile.skills)
    jd_names = set(jd.skills)
    additional = sorted(candidate - jd_names, key=str.lower)

    return MatchResult(
        score=round(score, 1),
        band=score_band(score),
        components=components,
        skill_matches=matches,
        additional_skills=additional,
        evidence=build_evidence(profile, jd, backend) if with_evidence else [],
        backend=backend.name,
        backend_label=backend.label,
        raw_similarity=round(raw_sim, 4),
        job_title=jd.title,
        notes=notes,
    )
