"""Shared text-processing helpers: section segmentation, degrees, dates."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

# --------------------------------------------------------------------------- #
# Section segmentation
# --------------------------------------------------------------------------- #


def _norm_header(line: str) -> str:
    line = line.strip().strip("#=*_-:|").strip()
    line = re.sub(r"\s+", " ", line).lower()
    return line.replace("&", "and")


def build_header_lookup(section_aliases: dict[str, list[str]]) -> dict[str, str]:
    lookup = {}
    for section, aliases in section_aliases.items():
        for alias in [section, *aliases]:
            lookup[_norm_header(alias)] = section
    return lookup


def segment_sections(text: str, header_lookup: dict[str, str], preamble: str = "header") -> dict[str, str]:
    """Split ``text`` into sections using known header names.

    A line is treated as a header when (after stripping decoration and a trailing
    colon) it equals a known alias, or when it starts with ``<alias>:`` followed
    by inline content (e.g. ``Skills: Python, SQL``).
    """
    sections: dict[str, list[str]] = {preamble: []}
    current = preamble
    for raw_line in text.split("\n"):
        line = raw_line.strip()
        if not line:
            sections.setdefault(current, []).append("")
            continue
        key = _norm_header(line)
        if len(key.split()) <= 6 and key in header_lookup:
            current = header_lookup[key]
            sections.setdefault(current, [])
            continue
        m = re.match(r"^([A-Za-z][A-Za-z &/'-]{1,40}?)\s*[:|]\s*(.+)$", line)
        if m and _norm_header(m.group(1)) in header_lookup:
            # Inline "Header: content" lines are attributed to that section but do
            # not switch the current section (e.g. "Tools: Docker" inside a job entry).
            target = header_lookup[_norm_header(m.group(1))]
            if current == preamble and target != preamble:
                current = target
            sections.setdefault(target, []).append(m.group(2).strip())
            continue
        sections.setdefault(current, []).append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items() if "\n".join(v).strip()}


def content_lines(text: str, min_chars: int = 3) -> list[str]:
    out = []
    for line in text.split("\n"):
        line = line.strip().lstrip("-*•>").strip()
        if len(line) >= min_chars:
            out.append(line)
    return out


# --------------------------------------------------------------------------- #
# Degrees and fields of study
# --------------------------------------------------------------------------- #
EDUCATION_LEVELS = {1: "Diploma / Associate", 2: "Bachelor's", 3: "Master's", 4: "Doctorate"}

_DEGREE_PATTERNS: list[tuple[int, re.Pattern]] = [
    (4, re.compile(r"\b(?:Ph\.?\s?D\.?|Doctor of Philosophy|Doctorate|Doctoral degree|D\.?Phil)\b", re.I)),
    (3, re.compile(
        r"\b(?:Master'?s?|Masters|M\.\s?Sc\.?|MSc|M\.S\.|M\.Tech|MTech|M\.E\.|MBA|M\.A\.|MCA|M\.Eng|MEng|MPhil|"
        r"postgraduate degree|post-graduate degree)(?![A-Za-z])", re.I)),
    (3, re.compile(r"(?<![A-Za-z])(?:MS|MA)(?=\s+(?:in|of)\b|\s*,\s*[A-Z])")),
    (2, re.compile(
        r"\b(?:Bachelor'?s?|Bachelors|B\.\s?Sc\.?|BSc|B\.S\.|B\.Tech|BTech|B\.E\.|B\.A\.|BCA|B\.\s?Com|BCom|BBA|"
        r"B\.Eng|BEng|undergraduate degree|four-year degree|4-year degree)(?![A-Za-z])", re.I)),
    (2, re.compile(r"(?<![A-Za-z])(?:BS|BA|BE)(?=\s+(?:in|of)\b|\s*,\s*[A-Z])")),
    (1, re.compile(r"\b(?:Diploma|Associate'?s? degree|Associate of|Associate degree|HND)\b", re.I)),
]

FIELDS_OF_STUDY = [
    "Computer Science", "Data Science", "Statistics", "Applied Mathematics", "Mathematics",
    "Information Technology", "Computer Engineering", "Software Engineering", "Electrical Engineering",
    "Electronics", "Mechanical Engineering", "Civil Engineering", "Physics", "Economics", "Econometrics",
    "Business Administration", "Business Analytics", "Finance", "Information Systems", "Artificial Intelligence",
    "Machine Learning", "Operations Research", "Bioinformatics", "Biology", "Chemistry", "Psychology",
    "Commerce", "Analytics", "Computational Linguistics", "Linguistics", "Engineering", "Accounting", "Marketing",
]
_FIELD_RES = [(f, re.compile(r"\b" + re.escape(f) + r"\b", re.I)) for f in FIELDS_OF_STUDY]


def detect_degree(text: str) -> tuple[int, str] | None:
    """Return the highest (level, matched_text) degree mention in ``text``."""
    best: tuple[int, str] | None = None
    for level, rx in _DEGREE_PATTERNS:
        m = rx.search(text)
        if m and (best is None or level > best[0]):
            best = (level, m.group(0))
    return best


def detect_degree_levels(text: str) -> list[int]:
    return sorted({level for level, rx in _DEGREE_PATTERNS if rx.search(text)})


def detect_fields(text: str) -> list[str]:
    found: list[str] = []
    for name, rx in _FIELD_RES:
        if rx.search(text) and not any(name.lower() in f.lower() for f in found):
            found.append(name)
    return found


# --------------------------------------------------------------------------- #
# Dates and experience ranges
# --------------------------------------------------------------------------- #
_MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12,
}
_MONTH_RX = (
    r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|"
    r"Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
)
_DATE_TOKEN = rf"(?:{_MONTH_RX}\.?,?\s+\d{{4}}|\d{{1,2}}\s*/\s*\d{{4}}|(?:19|20)\d{{2}})"
_OPEN_END = r"(?:present|current|now|today|ongoing|to date|date)"
DATE_RANGE_RE = re.compile(
    rf"(?P<start>{_DATE_TOKEN})\s*(?:-|–|—|to|till|until)\s*(?P<end>{_DATE_TOKEN}|{_OPEN_END})",
    re.I,
)
# Year-only dates are assumed to be mid-year (documented assumption).
YEAR_ONLY_MONTH = 6


@dataclass
class DateRange:
    text: str
    start: tuple[int, int]
    end: tuple[int, int]
    open_ended: bool

    @property
    def months(self) -> int:
        return (self.end[0] - self.start[0]) * 12 + (self.end[1] - self.start[1])


def _parse_date_token(token: str) -> tuple[int, int]:
    token = token.strip().lower().replace(",", "")
    m = re.match(r"([a-z]+)\.?\s+(\d{4})", token)
    if m:
        return int(m.group(2)), _MONTHS[m.group(1)[:4] if m.group(1)[:4] == "sept" else m.group(1)[:3]]
    m = re.match(r"(\d{1,2})\s*/\s*(\d{4})", token)
    if m:
        month = int(m.group(1))
        return int(m.group(2)), month if 1 <= month <= 12 else YEAR_ONLY_MONTH
    return int(token[:4]), YEAR_ONLY_MONTH


def find_date_ranges(text: str, today: date | None = None) -> list[DateRange]:
    today = today or date.today()
    ranges: list[DateRange] = []
    for m in DATE_RANGE_RE.finditer(text):
        start = _parse_date_token(m.group("start"))
        end_raw = m.group("end")
        open_ended = bool(re.fullmatch(_OPEN_END, end_raw.strip(), re.I))
        end = (today.year, today.month) if open_ended else _parse_date_token(end_raw)
        dr = DateRange(text=m.group(0), start=start, end=end, open_ended=open_ended)
        # Reject implausible ranges (reversed, future, or longer than 50 years).
        if 0 <= dr.months <= 600 and start <= (today.year, today.month):
            ranges.append(dr)
    return ranges


def merged_months(ranges: list[DateRange]) -> int:
    """Total months covered by ``ranges`` with overlaps counted once."""
    intervals = sorted((r.start[0] * 12 + r.start[1], r.end[0] * 12 + r.end[1]) for r in ranges)
    total, cur_s, cur_e = 0, None, None
    for s, e in intervals:
        if cur_s is None:
            cur_s, cur_e = s, e
        elif s <= cur_e:
            cur_e = max(cur_e, e)
        else:
            total += cur_e - cur_s
            cur_s, cur_e = s, e
    if cur_s is not None:
        total += cur_e - cur_s
    return total


_YEARS_RE = re.compile(
    r"(?P<lo>\d{1,2}(?:\.\d)?)\s*\+?\s*(?:(?:-|–|to)\s*(?P<hi>\d{1,2})\s*)?\+?\s*(?:years?|yrs?)\b",
    re.I,
)


def find_year_requirements(text: str, require_context: bool = True) -> list[tuple[float, float | None, str]]:
    """Find statements like '3+ years of experience' or '2-4 years'.

    Returns (low, high, sentence) tuples. With ``require_context`` the sentence
    must mention experience/working so that phrases like '4-year degree' are ignored.
    """
    out = []
    for line in text.split("\n"):
        for m in _YEARS_RE.finditer(line):
            following = line[m.end(): m.end() + 3]
            if following.startswith("-") or following.lower().startswith(" de"):  # "4-year degree"
                continue
            if require_context and not re.search(r"experience|experienced|working|professional|industry|hands-on", line, re.I):
                continue
            lo = float(m.group("lo"))
            hi = float(m.group("hi")) if m.group("hi") else None
            if 0 < lo <= 40:
                out.append((lo, hi, line.strip()))
    return out
