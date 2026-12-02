"""Local SQLite persistence for saved analyses and the learning plan.

Privacy design:

* Resume text - including evidence snippets quoted from the resume - the
  candidate's name and contact details are **never** stored. Only derived data
  is saved: skill names, years of experience, education level, the score
  breakdown and the job description.
* As defence in depth, every remaining string is passed through :func:`redact`
  (emails, phone numbers, profile URLs) before it is written.
* Every record can be deleted individually, and :func:`delete_all_data`
  removes everything. Data lives only in a local file (``storage/``).
"""
from __future__ import annotations

import json
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from .config import DB_PATH
from .jd_analysis import JobRequirements
from .matching import MatchResult
from .recommendations import Recommendation
from .resume_extraction import EMAIL_RE, GITHUB_RE, LINKEDIN_RE, ResumeProfile

LEARNING_STATUSES = ["Not started", "In progress", "Done"]

_SCHEMA = """
CREATE TABLE IF NOT EXISTS analyses (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at      TEXT NOT NULL,
    label           TEXT,
    job_title       TEXT,
    score           REAL NOT NULL,
    band            TEXT NOT NULL,
    backend         TEXT NOT NULL,
    profile_json    TEXT NOT NULL,
    jd_json         TEXT NOT NULL,
    result_json     TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS learning_items (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    skill           TEXT NOT NULL UNIQUE,
    category        TEXT,
    tier            INTEGER,
    tier_label      TEXT,
    status          TEXT NOT NULL DEFAULT 'Not started',
    notes           TEXT DEFAULT '',
    analysis_id     INTEGER REFERENCES analyses(id) ON DELETE SET NULL,
    created_at      TEXT NOT NULL,
    updated_at      TEXT NOT NULL
);
"""

_PHONE_REDACT_RE = re.compile(r"\+?\(?\d[\d\s().-]{8,}\d")


def redact(text: str) -> str:
    """Remove emails, phone-like digit runs and profile URLs from ``text``."""
    if not text:
        return text
    text = EMAIL_RE.sub("[email]", text)
    text = LINKEDIN_RE.sub("[profile-url]", text)
    text = GITHUB_RE.sub("[profile-url]", text)

    def _phone(m: re.Match) -> str:
        return "[phone]" if len(re.sub(r"\D", "", m.group(0))) >= 10 else m.group(0)

    return _PHONE_REDACT_RE.sub(_phone, text)


def redact_obj(obj):
    """Apply :func:`redact` to every string inside a JSON-like structure.

    (Redacting the serialised JSON text instead would corrupt numbers such as
    0.4545454545, which look like phone-number digit runs.)
    """
    if isinstance(obj, str):
        return redact(obj)
    if isinstance(obj, dict):
        return {k: redact_obj(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [redact_obj(v) for v in obj]
    return obj


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def connect(db_path: Path | str | None = None):
    path = Path(db_path or DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        conn.executescript(_SCHEMA)
        yield conn
        conn.commit()
    finally:
        conn.close()


def _strip_resume_text(result: dict) -> dict:
    """Remove every resume-derived text snippet from a serialised MatchResult."""
    result = json.loads(json.dumps(result))
    for m in result.get("skill_matches", []):
        m["resume_evidence"] = None
    for e in result.get("evidence", []):
        e["resume_line"] = None
    return result


def _profile_summary(profile: ResumeProfile) -> dict:
    """The only resume-derived data that is persisted (no text, no contact details)."""
    return {
        "skills": {name: {"category": s.category, "source": s.source, "demonstrated": s.demonstrated}
                   for name, s in profile.skills.items()},
        "years_experience": profile.years_experience,
        "highest_education_level": profile.highest_education_level,
        "fields_of_study": profile.fields_of_study,
    }


def save_analysis(profile: ResumeProfile, jd: JobRequirements, result: MatchResult,
                  label: str | None = None, db_path=None) -> int:
    result_json = json.dumps(redact_obj(_strip_resume_text(result.to_dict())))
    with connect(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO analyses (created_at, label, job_title, score, band, backend, profile_json, jd_json, result_json)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (_now(), label, jd.title, result.score, result.band, result.backend,
             json.dumps(_profile_summary(profile)), json.dumps(jd.to_dict()), result_json),
        )
        return int(cur.lastrowid)


def list_analyses(db_path=None) -> list[dict]:
    with connect(db_path) as conn:
        rows = conn.execute(
            "SELECT id, created_at, label, job_title, score, band, backend FROM analyses ORDER BY created_at DESC, id DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def get_analysis(analysis_id: int, db_path=None) -> dict | None:
    with connect(db_path) as conn:
        row = conn.execute("SELECT * FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
    if not row:
        return None
    d = dict(row)
    d["profile"] = json.loads(d.pop("profile_json"))
    d["jd"] = json.loads(d.pop("jd_json"))
    d["result"] = json.loads(d.pop("result_json"))
    return d


def delete_analysis(analysis_id: int, db_path=None) -> None:
    with connect(db_path) as conn:
        conn.execute("DELETE FROM analyses WHERE id = ?", (analysis_id,))


def add_learning_items(recs: list[Recommendation], analysis_id: int | None = None, db_path=None) -> int:
    """Add recommendations to the learning plan. Existing skills keep their status;
    their priority tier is upgraded if the new tier is more urgent. Returns #new items."""
    added = 0
    with connect(db_path) as conn:
        for r in recs:
            existing = conn.execute("SELECT id, tier FROM learning_items WHERE skill = ?", (r.skill,)).fetchone()
            if existing:
                if r.tier < (existing["tier"] or 99):
                    conn.execute("UPDATE learning_items SET tier = ?, tier_label = ?, updated_at = ? WHERE id = ?",
                                 (r.tier, r.tier_label, _now(), existing["id"]))
                continue
            conn.execute(
                "INSERT INTO learning_items (skill, category, tier, tier_label, status, analysis_id, created_at, updated_at)"
                " VALUES (?, ?, ?, ?, 'Not started', ?, ?, ?)",
                (r.skill, r.category, r.tier, r.tier_label, analysis_id, _now(), _now()),
            )
            added += 1
    return added


def list_learning_items(db_path=None) -> list[dict]:
    with connect(db_path) as conn:
        rows = conn.execute("SELECT * FROM learning_items ORDER BY tier, skill").fetchall()
    return [dict(r) for r in rows]


def update_learning_item(item_id: int, status: str | None = None, notes: str | None = None, db_path=None) -> None:
    if status is not None and status not in LEARNING_STATUSES:
        raise ValueError(f"Invalid status {status!r}; expected one of {LEARNING_STATUSES}")
    with connect(db_path) as conn:
        if status is not None:
            conn.execute("UPDATE learning_items SET status = ?, updated_at = ? WHERE id = ?", (status, _now(), item_id))
        if notes is not None:
            conn.execute("UPDATE learning_items SET notes = ?, updated_at = ? WHERE id = ?", (notes, _now(), item_id))


def delete_learning_item(item_id: int, db_path=None) -> None:
    with connect(db_path) as conn:
        conn.execute("DELETE FROM learning_items WHERE id = ?", (item_id,))


def delete_all_data(db_path=None) -> None:
    with connect(db_path) as conn:
        conn.execute("DELETE FROM learning_items")
        conn.execute("DELETE FROM analyses")
        conn.execute("DELETE FROM sqlite_sequence")


def export_all(db_path=None) -> dict:
    """Everything stored about the user, as JSON-serialisable data (data portability)."""
    with connect(db_path) as conn:
        analyses = [dict(r) for r in conn.execute("SELECT * FROM analyses ORDER BY id").fetchall()]
        items = [dict(r) for r in conn.execute("SELECT * FROM learning_items ORDER BY id").fetchall()]
    for a in analyses:
        for key in ("profile_json", "jd_json", "result_json"):
            a[key.replace("_json", "")] = json.loads(a.pop(key))
    return {"exported_at": _now(), "analyses": analyses, "learning_items": items}
