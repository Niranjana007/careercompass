"""Structured information extraction from resume text.

Produces a :class:`ResumeProfile` - the editable, structured representation the
user reviews and corrects in the UI before any matching happens.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from datetime import date

from .taxonomy import CUSTOM_CATEGORY, SkillTaxonomy, load_taxonomy
from .textutils import (
    EDUCATION_LEVELS,
    build_header_lookup,
    content_lines,
    detect_degree,
    detect_fields,
    find_date_ranges,
    find_year_requirements,
    merged_months,
    segment_sections,
)

RESUME_SECTIONS: dict[str, list[str]] = {
    "summary": ["professional summary", "profile", "about me", "about", "objective", "career objective",
                "professional profile", "career summary", "executive summary"],
    "experience": ["work experience", "professional experience", "employment history", "work history",
                   "career history", "relevant experience", "employment", "internships", "internship experience",
                   "experience and internships"],
    "education": ["academic background", "academic qualifications", "educational background",
                  "education and training", "qualifications", "academics"],
    "skills": ["technical skills", "core skills", "key skills", "skills and tools", "skills & tools",
               "technologies", "tech stack", "core competencies", "competencies", "tools", "tools and technologies",
               "technical proficiencies", "skill set", "skillset", "areas of expertise", "expertise"],
    "projects": ["personal projects", "academic projects", "selected projects", "key projects", "portfolio",
                 "project experience", "notable projects"],
    "certifications": ["certificates", "licenses and certifications", "licenses & certifications",
                       "certifications and courses", "courses", "training", "professional development",
                       "courses and certifications", "certification"],
    "achievements": ["awards", "honors", "honours", "accomplishments", "awards and achievements"],
    "publications": ["research", "papers", "publications and talks"],
    "languages": ["spoken languages", "language skills"],
    "interests": ["hobbies", "hobbies and interests", "volunteering", "volunteer experience", "extracurricular activities"],
}
_HEADER_LOOKUP = build_header_lookup(RESUME_SECTIONS)

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"(?<!\w)(\+?\(?\d[\d\s().-]{8,}\d)(?!\w)")
LINKEDIN_RE = re.compile(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[\w%-]+/?", re.I)
GITHUB_RE = re.compile(r"(?:https?://)?(?:www\.)?github\.com/[\w-]+/?", re.I)
YEAR_RE = re.compile(r"\b(19[5-9]\d|20\d{2})\b")
CERT_RE = re.compile(
    r"((?:AWS|Microsoft|Google|Azure|Databricks|Snowflake|Oracle|Cisco|CompTIA|IBM|Tableau|Salesforce|TensorFlow)"
    r"[^\n,;|]{0,60}?Certifi(?:ed|cate|cation)[^\n,;|]{0,60}|Certified [A-Z][^\n,;|]{3,70})"
)


@dataclass
class EducationEntry:
    level: int
    level_label: str
    degree_text: str
    fields: list[str]
    year: int | None
    line: str


@dataclass
class ExperienceEntry:
    title: str
    date_text: str
    months: int
    open_ended: bool
    line: str


@dataclass
class ProfileSkill:
    name: str
    category: str
    source: str = "extracted"          # "extracted" or "user"
    sections: list[str] = field(default_factory=list)
    evidence: list[str] = field(default_factory=list)
    mentions: int = 0

    @property
    def demonstrated(self) -> bool:
        """True when the skill appears in experience/projects, not only a skills list."""
        return any(s in ("experience", "projects") for s in self.sections)


@dataclass
class ResumeProfile:
    name: str | None = None
    contact: dict[str, str | None] = field(default_factory=dict)
    sections: dict[str, str] = field(default_factory=dict)
    education: list[EducationEntry] = field(default_factory=list)
    highest_education_level: int | None = None
    fields_of_study: list[str] = field(default_factory=list)
    experience: list[ExperienceEntry] = field(default_factory=list)
    years_experience: float | None = None
    years_method: str = "not found"
    stated_years: float | None = None
    certifications: list[str] = field(default_factory=list)
    projects: list[str] = field(default_factory=list)
    skills: dict[str, ProfileSkill] = field(default_factory=dict)
    raw_text: str = ""

    # ----------------------------------------------------------- convenience
    @property
    def highest_education_label(self) -> str | None:
        return EDUCATION_LEVELS.get(self.highest_education_level) if self.highest_education_level else None

    def skill_names(self) -> list[str]:
        return list(self.skills)

    def skills_by_category(self) -> dict[str, list[str]]:
        out: dict[str, list[str]] = {}
        for s in self.skills.values():
            out.setdefault(s.category, []).append(s.name)
        return out

    def set_skills(self, names: list[str], taxonomy: SkillTaxonomy | None = None) -> None:
        """Replace the skill list with user-confirmed names, keeping evidence where available."""
        taxonomy = taxonomy or load_taxonomy()
        new: dict[str, ProfileSkill] = {}
        for raw in names:
            raw = raw.strip()
            if not raw:
                continue
            canonical = taxonomy.resolve(raw) or raw
            if canonical in self.skills:
                new[canonical] = self.skills[canonical]
            else:
                new[canonical] = ProfileSkill(name=canonical, category=taxonomy.category_of(canonical), source="user")
        self.skills = new

    # -------------------------------------------------------- serialisation
    def to_dict(self) -> dict:
        d = asdict(self)
        d["highest_education_label"] = self.highest_education_label
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "ResumeProfile":
        d = dict(d)
        d.pop("highest_education_label", None)
        d["education"] = [EducationEntry(**e) for e in d.get("education", [])]
        d["experience"] = [ExperienceEntry(**e) for e in d.get("experience", [])]
        d["skills"] = {k: ProfileSkill(**v) for k, v in d.get("skills", {}).items()}
        return cls(**d)


# --------------------------------------------------------------------------- #
# Extraction helpers
# --------------------------------------------------------------------------- #
def _extract_contact(text: str) -> dict[str, str | None]:
    head = text[:1500]
    email = EMAIL_RE.search(head) or EMAIL_RE.search(text)
    phone = None
    for m in PHONE_RE.finditer(head):
        digits = re.sub(r"\D", "", m.group(1))
        if 10 <= len(digits) <= 15 and not find_date_ranges(m.group(1)):
            phone = m.group(1).strip()
            break
    linkedin = LINKEDIN_RE.search(text)
    github = GITHUB_RE.search(text)
    return {
        "email": email.group(0) if email else None,
        "phone": phone,
        "linkedin": linkedin.group(0) if linkedin else None,
        "github": github.group(0) if github else None,
    }


def _extract_name(header_text: str) -> str | None:
    for line in content_lines(header_text)[:4]:
        if EMAIL_RE.search(line) or re.search(r"\d", line) or "|" in line:
            continue
        words = line.split()
        if 2 <= len(words) <= 4 and all(re.fullmatch(r"[A-Za-z][A-Za-z.'-]*", w) for w in words):
            return line.title() if line.isupper() else line
    return None


def _extract_education(section_text: str) -> list[EducationEntry]:
    entries: list[EducationEntry] = []
    lines = content_lines(section_text)
    for i, line in enumerate(lines):
        found = detect_degree(line)
        if not found:
            continue
        level, degree_text = found
        context = line + " " + (lines[i + 1] if i + 1 < len(lines) else "")
        years = [int(y) for y in YEAR_RE.findall(context)]
        # Field of study usually follows the degree and precedes the institution
        # ("M.Sc. in Statistics, Northmere University"); look there first so that
        # institution names ("College of Engineering") are not mistaken for fields.
        after = line[line.find(degree_text) + len(degree_text):] if degree_text in line else line
        field_part = re.split(r",|\||\s[-–—]\s|\bUniversity\b|\bCollege\b|\bInstitute\b|\bSchool\b", after)[0]
        entries.append(
            EducationEntry(
                level=level,
                level_label=EDUCATION_LEVELS[level],
                degree_text=degree_text,
                fields=detect_fields(field_part) or detect_fields(line) or detect_fields(context),
                year=max(years) if years else None,
                line=line,
            )
        )
    return entries


def _extract_experience(section_text: str, today: date) -> tuple[list[ExperienceEntry], int]:
    entries: list[ExperienceEntry] = []
    lines = content_lines(section_text, min_chars=1)
    all_ranges = []
    for i, line in enumerate(lines):
        ranges = find_date_ranges(line, today)
        if not ranges:
            continue
        dr = ranges[0]
        all_ranges.append(dr)
        title = line.replace(dr.text, " ")
        title = re.sub(r"[\s|,–—()-]+$", "", re.sub(r"^[\s|,–—()-]+", "", title)).strip()
        title = re.sub(r"\s*[|]\s*$", "", title)
        if len(title) < 3 and i > 0:
            title = lines[i - 1]
        entries.append(ExperienceEntry(title=title[:120], date_text=dr.text, months=dr.months,
                                       open_ended=dr.open_ended, line=line[:200]))
    return entries, merged_months(all_ranges)


def _extract_certifications(section_text: str | None, full_text: str) -> list[str]:
    certs: list[str] = []
    if section_text:
        for line in content_lines(section_text):
            if len(line) <= 140:
                certs.append(line)
    for m in CERT_RE.finditer(full_text):
        value = m.group(1).strip(" .-")
        if not any(value.lower() in c.lower() or c.lower() in value.lower() for c in certs):
            certs.append(value)
    return certs[:15]


def _extract_projects(section_text: str | None) -> list[str]:
    if not section_text:
        return []
    raw_lines = [ln.strip() for ln in section_text.split("\n") if ln.strip()]
    titles = [ln for ln in raw_lines if not ln.startswith(("-", "*")) and len(ln) <= 120]
    chosen = titles or [ln.lstrip("-* ").strip() for ln in raw_lines]
    return chosen[:10]


def extract_profile(text: str, taxonomy: SkillTaxonomy | None = None, today: date | None = None) -> ResumeProfile:
    """Build a :class:`ResumeProfile` from resume text."""
    taxonomy = taxonomy or load_taxonomy()
    today = today or date.today()
    sections = segment_sections(text, _HEADER_LOOKUP)
    profile = ResumeProfile(raw_text=text, sections=sections)

    profile.contact = _extract_contact(text)
    profile.name = _extract_name(sections.get("header", ""))

    # Education: prefer the education section; fall back to the whole text.
    profile.education = _extract_education(sections.get("education") or text)
    if profile.education:
        profile.highest_education_level = max(e.level for e in profile.education)
        fields: list[str] = []
        for e in profile.education:
            for f in e.fields:
                if f not in fields:
                    fields.append(f)
        profile.fields_of_study = fields

    # Experience: date ranges in the experience section (or in the text outside education).
    exp_text = sections.get("experience")
    if not exp_text:
        exp_text = "\n".join(v for k, v in sections.items() if k not in ("education", "certifications"))
    profile.experience, months = _extract_experience(exp_text, today)
    stated = find_year_requirements(sections.get("summary", "") + "\n" + sections.get("header", ""))
    profile.stated_years = max((lo for lo, _, _ in stated), default=None)
    if months > 0:
        profile.years_experience = round(months / 12, 1)
        profile.years_method = "computed from employment date ranges (overlaps merged)"
    elif profile.stated_years:
        profile.years_experience = profile.stated_years
        profile.years_method = "taken from a stated 'X years of experience' phrase"

    profile.certifications = _extract_certifications(sections.get("certifications"), text)
    profile.projects = _extract_projects(sections.get("projects"))

    # Skills: detect per section so we know where each skill is evidenced.
    for section_name, section_text in sections.items():
        for name, mention in taxonomy.find(section_text).items():
            ps = profile.skills.get(name)
            if ps is None:
                ps = ProfileSkill(name=name, category=mention.category)
                profile.skills[name] = ps
            ps.mentions += mention.count
            if section_name not in ps.sections:
                ps.sections.append(section_name)
            for ev in mention.evidence:
                if ev not in ps.evidence and len(ps.evidence) < 3:
                    ps.evidence.append(ev)
    return profile


def skill_category(name: str, taxonomy: SkillTaxonomy | None = None) -> str:
    taxonomy = taxonomy or load_taxonomy()
    return taxonomy.category_of(name) if name in taxonomy.skills else CUSTOM_CATEGORY
