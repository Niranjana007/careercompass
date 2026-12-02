"""Skill-gap prioritisation and learning recommendations.

Priority tiers (lower = more urgent):

1. Required skill, missing
2. Required skill, partial match (a related skill is present)
3. Preferred skill, missing
4. Preferred skill, partial match

Recommendations are informational learning suggestions drawn from a curated
reference file (data/reference/learning_paths.json). They are not guarantees
of employability.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from functools import lru_cache

from .config import LEARNING_PATHS_PATH
from .matching import MatchResult, SkillMatch

TIERS = {
    ("required", "missing"): (1, "Required - missing"),
    ("required", "partial"): (2, "Required - partial match"),
    ("preferred", "missing"): (3, "Preferred - missing"),
    ("preferred", "partial"): (4, "Preferred - partial match"),
}


@dataclass
class Recommendation:
    skill: str
    category: str
    tier: int
    tier_label: str
    reason: str
    topics: list[str]
    project_idea: str
    resources: list[dict] = field(default_factory=list)
    builds_on: str | None = None
    generic: bool = False          # True when only a category-level template was available

    def to_dict(self) -> dict:
        return asdict(self)


@lru_cache(maxsize=1)
def load_learning_paths() -> dict:
    with open(LEARNING_PATHS_PATH, encoding="utf-8") as fh:
        return json.load(fh)


def _reason(m: SkillMatch) -> str:
    if m.status == "partial":
        return (f"The role {'requires' if m.importance == 'required' else 'prefers'} {m.skill}. "
                f"You already have {m.via}, a related skill - focus on what differs.")
    if m.importance == "required":
        return f"Listed as a requirement for this role and not found in your resume."
    return f"Listed as preferred/nice-to-have for this role and not found in your resume."


def prioritised_gaps(result: MatchResult) -> list[SkillMatch]:
    gaps = [m for m in result.skill_matches if (m.importance, m.status) in TIERS]
    return sorted(gaps, key=lambda m: (TIERS[(m.importance, m.status)][0], m.category, m.skill.lower()))


def recommend(result: MatchResult, limit: int | None = None) -> list[Recommendation]:
    paths = load_learning_paths()
    recs: list[Recommendation] = []
    for m in prioritised_gaps(result):
        tier, label = TIERS[(m.importance, m.status)]
        entry = paths["skills"].get(m.skill)
        generic = entry is None
        if entry is None:
            entry = paths["category_defaults"].get(m.category) or paths["category_defaults"]["Other / Custom"]
        recs.append(Recommendation(
            skill=m.skill, category=m.category, tier=tier, tier_label=label, reason=_reason(m),
            topics=list(entry.get("topics", [])), project_idea=entry.get("project", ""),
            resources=list(entry.get("resources", [])), builds_on=m.via if m.status == "partial" else None,
            generic=generic,
        ))
    return recs[:limit] if limit else recs


def strengths(result: MatchResult) -> list[SkillMatch]:
    """Requirements the candidate satisfies, strongest evidence first."""
    order = {"matched": 0, "inferred": 1}
    return sorted([m for m in result.skill_matches if m.status in order],
                  key=lambda m: (m.importance != "required", order[m.status], m.skill.lower()))
