"""Job-description analysis: required vs preferred skills, experience, education."""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

from .taxonomy import SkillTaxonomy, load_taxonomy
from .textutils import (
    EDUCATION_LEVELS,
    build_header_lookup,
    content_lines,
    detect_degree_levels,
    detect_fields,
    find_year_requirements,
    segment_sections,
)

JD_SECTIONS: dict[str, list[str]] = {
    "required": [
        "requirements", "required qualifications", "minimum qualifications", "basic qualifications",
        "qualifications", "what you'll need", "what you will need", "what we're looking for",
        "what we are looking for", "must have", "must-have", "must haves", "must-haves", "required skills",
        "you have", "who you are", "skills and experience", "key requirements", "requirements and skills",
        "about you", "your profile", "your skills", "essential skills", "essential criteria", "key skills",
        "what you bring", "skills and qualifications", "qualifications and skills", "technical requirements",
    ],
    "preferred": [
        "preferred qualifications", "nice to have", "nice-to-have", "nice to haves", "bonus points", "bonus",
        "desirable", "desirable skills", "desirable criteria", "good to have", "pluses", "additional qualifications",
        "preferred skills", "it would be great if you have", "extra credit", "bonus skills", "preferred experience",
    ],
    "responsibilities": [
        "key responsibilities", "what you'll do", "what you will do", "the role", "role overview", "duties",
        "your responsibilities", "day to day", "in this role you will", "your role", "what the job involves",
        "job responsibilities", "role and responsibilities", "the opportunity", "your impact",
    ],
    "about": [
        "about us", "about the company", "who we are", "benefits", "what we offer", "perks", "why join us",
        "compensation", "equal opportunity", "our culture", "about the team", "location", "how to apply",
        "salary", "perks and benefits", "company overview",
    ],
}
_HEADER_LOOKUP = build_header_lookup(JD_SECTIONS)

PREFERRED_CUE = re.compile(
    r"\b(preferred|nice[- ]to[- ]have|a plus|plus\b|bonus|desirable|advantageous|good to have|ideally|"
    r"familiarity with|exposure to|beneficial|would be great|not required|optional)\b",
    re.I,
)
REQUIRED_CUE = re.compile(r"\b(required|must|essential|mandatory|minimum)\b", re.I)


@dataclass
class JDSkill:
    name: str
    category: str
    importance: str                 # "required" | "preferred"
    source: str = "extracted"       # "extracted" | "user"
    evidence: list[str] = field(default_factory=list)
    sections: list[str] = field(default_factory=list)


@dataclass
class JobRequirements:
    title: str | None = None
    skills: dict[str, JDSkill] = field(default_factory=dict)
    min_years: float | None = None
    max_years: float | None = None
    years_evidence: str | None = None
    education_level: int | None = None
    education_evidence: str | None = None
    education_flexible: bool = False
    fields_of_study: list[str] = field(default_factory=list)
    responsibilities: list[str] = field(default_factory=list)
    requirement_lines: list[str] = field(default_factory=list)
    sections_found: list[str] = field(default_factory=list)
    raw_text: str = ""

    @property
    def education_label(self) -> str | None:
        return EDUCATION_LEVELS.get(self.education_level) if self.education_level else None

    @property
    def required_skills(self) -> list[str]:
        return [s.name for s in self.skills.values() if s.importance == "required"]

    @property
    def preferred_skills(self) -> list[str]:
        return [s.name for s in self.skills.values() if s.importance == "preferred"]

    def set_skills(self, required: list[str], preferred: list[str], taxonomy: SkillTaxonomy | None = None) -> None:
        """Replace skills with user-confirmed lists (required wins on conflicts)."""
        taxonomy = taxonomy or load_taxonomy()
        new: dict[str, JDSkill] = {}
        for importance, names in (("required", required), ("preferred", preferred)):
            for raw in names:
                raw = raw.strip()
                if not raw:
                    continue
                canonical = taxonomy.resolve(raw) or raw
                if canonical in new:
                    continue
                existing = self.skills.get(canonical)
                if existing:
                    new[canonical] = JDSkill(**{**asdict(existing), "importance": importance})
                else:
                    new[canonical] = JDSkill(name=canonical, category=taxonomy.category_of(canonical),
                                             importance=importance, source="user")
        self.skills = new

    def to_dict(self) -> dict:
        d = asdict(self)
        d["education_label"] = self.education_label
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "JobRequirements":
        d = dict(d)
        d.pop("education_label", None)
        d["skills"] = {k: JDSkill(**v) for k, v in d.get("skills", {}).items()}
        return cls(**d)


def _clauses(line: str) -> list[str]:
    parts = re.split(r";|(?<=[a-z0-9)])\.\s+(?=[A-Z])", line)
    return [p.strip() for p in parts if p.strip()]


def _guess_title(text: str) -> str | None:
    m = re.search(r"^(?:job title|position|role)\s*[:\-]\s*(.+)$", text, re.I | re.M)
    if m:
        return m.group(1).strip()[:100]
    for line in content_lines(text)[:3]:
        if line.lower() in _HEADER_LOOKUP:
            continue
        if len(line.split()) <= 10 and not line.endswith("."):
            return line[:100]
    return None


def analyze_job_description(text: str, taxonomy: SkillTaxonomy | None = None) -> JobRequirements:
    taxonomy = taxonomy or load_taxonomy()
    sections = segment_sections(text, _HEADER_LOOKUP, preamble="intro")
    jd = JobRequirements(raw_text=text, title=_guess_title(text), sections_found=[s for s in sections if s != "intro"])
    has_requirement_sections = any(s in sections for s in ("required", "preferred"))

    for section_name, section_text in sections.items():
        if section_name == "about":
            continue
        default = "preferred" if section_name == "preferred" else "required"
        for line in content_lines(section_text):
            # Degree lines ("Bachelor's in Statistics or Machine Learning") name fields
            # of study, not skill requirements - skip skill detection on them.
            if detect_degree_levels(line):
                continue
            for clause in _clauses(line):
                mentions = taxonomy.find(clause)
                if not mentions:
                    continue
                importance = default
                if PREFERRED_CUE.search(clause) and not REQUIRED_CUE.search(clause):
                    importance = "preferred"
                elif section_name == "preferred" and REQUIRED_CUE.search(clause):
                    importance = "required"
                for name, mention in mentions.items():
                    existing = jd.skills.get(name)
                    if existing is None:
                        existing = JDSkill(name=name, category=mention.category, importance=importance)
                        jd.skills[name] = existing
                    elif importance == "required":
                        existing.importance = "required"
                    if section_name not in existing.sections:
                        existing.sections.append(section_name)
                    if clause not in existing.evidence and len(existing.evidence) < 3:
                        existing.evidence.append(clause[:200])

    # Experience requirement: prefer statements in requirement sections.
    req_text = sections.get("required", "") if has_requirement_sections else text
    pref_text = sections.get("preferred", "")
    year_hits = find_year_requirements(req_text)
    if not year_hits and has_requirement_sections:
        year_hits = [h for h in find_year_requirements(text) if h[2] not in pref_text]
    year_hits = [h for h in year_hits if not (PREFERRED_CUE.search(h[2]) and not REQUIRED_CUE.search(h[2]))]
    if year_hits:
        lo, hi, sentence = max(year_hits, key=lambda h: h[0])  # overall requirement is usually the largest
        jd.min_years, jd.max_years, jd.years_evidence = lo, hi, sentence[:200]

    # Education requirement: the lowest degree level named in a required context.
    edu_source = req_text if has_requirement_sections else text
    for line in content_lines(edu_source):
        if PREFERRED_CUE.search(line) and not REQUIRED_CUE.search(line):
            continue
        levels = detect_degree_levels(line)
        if levels:
            if jd.education_level is None or min(levels) < jd.education_level:
                jd.education_level = min(levels)
                jd.education_evidence = line[:200]
            if re.search(r"equivalent|or related experience|or similar experience", line, re.I):
                jd.education_flexible = True
            for f in detect_fields(line):
                if f not in jd.fields_of_study:
                    jd.fields_of_study.append(f)

    jd.responsibilities = content_lines(sections.get("responsibilities", ""), min_chars=15)[:15]
    req_lines: list[str] = []
    for key in ("required", "preferred", "responsibilities"):
        req_lines.extend(content_lines(sections.get(key, ""), min_chars=20))
    if not req_lines:
        req_lines = [ln for ln in content_lines(text, min_chars=20) if len(ln.split()) >= 4]
    jd.requirement_lines = req_lines[:30]
    return jd
