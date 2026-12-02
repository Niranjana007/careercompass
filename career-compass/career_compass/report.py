"""Career readiness report generation (Markdown and PDF).

Reports deliberately exclude contact details. They include the disclaimer that
the score is a similarity indicator and not a hiring probability.
"""
from __future__ import annotations

from datetime import datetime

from .jd_analysis import JobRequirements
from .matching import MatchResult
from .recommendations import Recommendation, strengths
from .resume_extraction import ResumeProfile

DISCLAIMER = (
    "The compatibility score is an application-specific similarity indicator computed with a documented, "
    "transparent weighting method. It is not a probability of being shortlisted or hired. Recommendations are "
    "informational and do not guarantee employment outcomes."
)

STATUS_SYMBOL = {"matched": "Matched", "inferred": "Inferred", "partial": "Partial", "missing": "Missing"}


def _fmt(v: float | None) -> str:
    return "n/a" if v is None else f"{v:.0f}"


def build_markdown_report(profile: ResumeProfile, jd: JobRequirements, result: MatchResult,
                          recs: list[Recommendation], generated: datetime | None = None) -> str:
    generated = generated or datetime.now()
    title = jd.title or "Target role"
    out: list[str] = []
    w = out.append
    w("# Career Readiness Report")
    w("")
    w(f"**Target role:** {title}  ")
    w(f"**Generated:** {generated:%Y-%m-%d %H:%M}  ")
    w(f"**Compatibility score:** {result.score:.0f}/100 - {result.band}  ")
    w(f"**Text-similarity method:** {result.backend_label}")
    w("")
    w(f"> {DISCLAIMER}")
    w("")

    w("## Score breakdown")
    w("")
    w("| Component | Value (0-100) | Weight used | Contribution | How it was computed |")
    w("|---|---:|---:|---:|---|")
    for c in result.components:
        weight = f"{c.weight:.0%}" if c.value is not None else "excluded"
        w(f"| {c.label} | {_fmt(c.value)} | {weight} | {c.contribution:.1f} | {c.explanation} |")
    w(f"| **Total** | | | **{result.score:.1f}** | |")
    for note in result.notes:
        w(f"\n_{note}_")
    w("")

    w("## Candidate profile summary")
    w("")
    w(f"- Experience: {profile.years_experience if profile.years_experience is not None else 'not detected'} years "
      f"({profile.years_method})")
    w(f"- Highest education: {profile.highest_education_label or 'not detected'}"
      + (f" - {', '.join(profile.fields_of_study)}" if profile.fields_of_study else ""))
    if profile.certifications:
        w(f"- Certifications: {'; '.join(profile.certifications[:6])}")
    w(f"- Skills identified: {len(profile.skills)}")
    for cat, names in sorted(profile.skills_by_category().items()):
        w(f"  - *{cat}:* {', '.join(sorted(names, key=str.lower))}")
    w("")

    w("## Requirement-by-requirement skill comparison")
    w("")
    w("| Skill | Importance | Status | Explanation |")
    w("|---|---|---|---|")
    for m in result.skill_matches:
        w(f"| {m.skill} | {m.importance} | {STATUS_SYMBOL[m.status]} | {m.explanation} |")
    w("")

    st = strengths(result)
    if st:
        w("## Strengths for this role")
        w("")
        for m in st[:12]:
            ev = f' - evidence: "{m.resume_evidence}"' if m.resume_evidence else ""
            w(f"- **{m.skill}** ({m.importance}){ev}")
        w("")
    if result.additional_skills:
        w(f"**Additional skills not requested by this job description:** {', '.join(result.additional_skills)}")
        w("")

    w("## Learning priorities")
    w("")
    if not recs:
        w("No skill gaps were identified against this job description.")
    for i, r in enumerate(recs, 1):
        w(f"### {i}. {r.skill} - {r.tier_label}")
        w(f"{r.reason}")
        w("")
        w(f"- **Focus topics:** {'; '.join(r.topics)}")
        w(f"- **Portfolio project idea:** {r.project_idea}")
        if r.resources:
            res = "; ".join(f"[{x['title']}]({x['url']})" if x.get("url") else x["title"] for x in r.resources)
            w(f"- **Resources:** {res}")
        if r.generic:
            w("- _General guidance for this skill category (no skill-specific entry in the learning-path file)._")
        w("")

    if result.evidence:
        supported = [e for e in result.evidence if e.supported]
        unsupported = [e for e in result.evidence if not e.supported]
        w("## Requirement evidence map")
        w("")
        w(f"{len(supported)} of {len(result.evidence)} job-description lines have a resume line above the "
          f"similarity threshold. Lines without clear support may be worth addressing explicitly in your resume "
          f"(if you genuinely have the experience).")
        w("")
        for e in unsupported[:10]:
            w(f"- {e.requirement}")
        w("")

    w("## Method and limitations")
    w("")
    w("- Skills are detected with a curated taxonomy and rule-based matching; unusual phrasing can be missed. "
      "Extracted data was presented for review and correction before scoring.")
    w("- Years of experience are estimated from date ranges; overlapping roles are counted once.")
    w("- Job descriptions can be ambiguous about what is required versus preferred.")
    w("- Full scoring method: docs/SCORING_METHOD.md in the project repository.")
    w("")
    return "\n".join(out)


# --------------------------------------------------------------------------- #
# PDF
# --------------------------------------------------------------------------- #
_PDF_REPLACEMENTS = {
    "–": "-", "—": "-", "‘": "'", "’": "'", "“": '"', "”": '"',
    "…": "...", "•": "-", " ": " ", "→": "->", "≤": "<=", "≥": ">=",
}


def _latin1(text: str) -> str:
    for k, v in _PDF_REPLACEMENTS.items():
        text = text.replace(k, v)
    return text.encode("latin-1", "replace").decode("latin-1")


def build_pdf_report(profile: ResumeProfile, jd: JobRequirements, result: MatchResult,
                     recs: list[Recommendation], generated: datetime | None = None) -> bytes:
    from fpdf import FPDF
    from fpdf.enums import XPos, YPos

    generated = generated or datetime.now()
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_margins(15, 15, 15)
    pdf.add_page()
    nl = dict(new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def heading(text: str, size: int = 13):
        pdf.ln(2)
        pdf.set_font("Helvetica", "B", size)
        pdf.set_text_color(18, 52, 86)
        pdf.multi_cell(0, 7, _latin1(text), **nl)
        pdf.set_text_color(0, 0, 0)
        pdf.set_font("Helvetica", "", 9.5)

    def para(text: str, style: str = "", h: float = 5):
        pdf.set_font("Helvetica", style, 9.5)
        pdf.multi_cell(0, h, _latin1(text), **nl)

    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(18, 52, 86)
    pdf.cell(0, 10, "Career Readiness Report", **nl)
    pdf.set_text_color(0, 0, 0)
    para(f"Target role: {jd.title or 'Target role'}")
    para(f"Generated: {generated:%Y-%m-%d %H:%M}    Text-similarity method: {result.backend_label}")
    pdf.ln(2)
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(0, 9, _latin1(f"Compatibility score: {result.score:.0f}/100  ({result.band})"), **nl)
    pdf.set_font("Helvetica", "I", 8.5)
    pdf.multi_cell(0, 4.5, _latin1(DISCLAIMER), **nl)

    heading("Score breakdown")
    with pdf.table(col_widths=(40, 20, 20, 22, 78), text_align=("LEFT", "RIGHT", "RIGHT", "RIGHT", "LEFT"),
                   line_height=4.6) as table:
        pdf.set_font("Helvetica", "", 8.5)
        table.row(["Component", "Value", "Weight", "Contribution", "How it was computed"])
        for c in result.components:
            weight = f"{c.weight:.0%}" if c.value is not None else "excluded"
            table.row([_latin1(c.label), _fmt(c.value), weight, f"{c.contribution:.1f}", _latin1(c.explanation)])
        table.row(["Total", "", "", f"{result.score:.1f}", ""])
    for note in result.notes:
        para(note, "I")

    heading("Candidate profile summary")
    years = profile.years_experience if profile.years_experience is not None else "not detected"
    para(f"Experience: {years} years ({profile.years_method})")
    edu = profile.highest_education_label or "not detected"
    if profile.fields_of_study:
        edu += " - " + ", ".join(profile.fields_of_study)
    para(f"Highest education: {edu}")
    for cat, names in sorted(profile.skills_by_category().items()):
        para(f"{cat}: {', '.join(sorted(names, key=str.lower))}")

    heading("Skill comparison")
    with pdf.table(col_widths=(42, 22, 20, 96), line_height=4.6) as table:
        pdf.set_font("Helvetica", "", 8.5)
        table.row(["Skill", "Importance", "Status", "Explanation"])
        for m in result.skill_matches:
            table.row([_latin1(m.skill), m.importance, STATUS_SYMBOL[m.status], _latin1(m.explanation)])

    heading("Learning priorities")
    if not recs:
        para("No skill gaps were identified against this job description.")
    for i, r in enumerate(recs[:10], 1):
        para(f"{i}. {r.skill} - {r.tier_label}", "B")
        para(r.reason)
        para("Focus topics: " + "; ".join(r.topics))
        para("Project idea: " + r.project_idea)
        if r.resources:
            para("Resources: " + "; ".join(f"{x['title']} ({x['url']})" if x.get("url") else x["title"]
                                          for x in r.resources))
        pdf.ln(1)

    heading("Method and limitations")
    for line in (
        "Skills are detected with a curated taxonomy and rule-based matching; unusual phrasing can be missed.",
        "Years of experience are estimated from date ranges; overlapping roles are counted once.",
        "Job descriptions can be ambiguous about what is required versus preferred.",
        "The score is a similarity indicator, not a hiring probability.",
    ):
        para("- " + line)
    return bytes(pdf.output())
