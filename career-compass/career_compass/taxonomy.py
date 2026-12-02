"""Skill taxonomy loading and skill detection in free text.

Skill detection is deliberately rule-based (curated taxonomy + compiled regular
expressions) rather than a statistical NER model:

* it is deterministic and explainable - every detected skill comes with the
  line of text that triggered it;
* it needs no model download;
* adding a skill or alias is a one-line JSON change.

Matching rules (documented in docs/SCORING_METHOD.md):

* Aliases are matched case-insensitively with alphanumeric boundaries, so
  ``Java`` does not match inside ``JavaScript`` and ``SQL`` does not match
  inside ``PostgreSQL``.
* Short all-uppercase aliases (<= 5 characters, e.g. ``NER``, ``RAG``,
  ``BERT``) are matched case-sensitively to avoid hits on ordinary words/names.
* Ambiguous names (``R``, ``C``, ``Go``, ``Excel``, ``Spark`` ...) use explicit
  case-sensitive regex ``patterns`` from the taxonomy file.
* Multi-word aliases tolerate variable whitespace/hyphenation.
"""
from __future__ import annotations

import json
import re
from collections import deque
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from .config import TAXONOMY_PATH

CUSTOM_CATEGORY = "Other / Custom"

_BOUNDARY_BEFORE = r"(?<![A-Za-z0-9.])"
_BOUNDARY_AFTER = r"(?![A-Za-z0-9+#])"


@dataclass(frozen=True)
class Skill:
    name: str
    category: str
    aliases: tuple[str, ...] = ()
    patterns: tuple[str, ...] = ()
    groups: tuple[str, ...] = ()
    implies: tuple[str, ...] = ()
    match_name: bool = True


@dataclass
class SkillMention:
    """A skill detected in a piece of text."""

    skill: str
    category: str
    count: int = 0
    evidence: list[str] = field(default_factory=list)


def _alias_to_regex(alias: str) -> tuple[str, bool]:
    """Return (regex, case_sensitive) for a literal alias."""
    alias = alias.strip()
    letters = [c for c in alias if c.isalpha()]
    case_sensitive = bool(letters) and len(alias) <= 5 and alias == alias.upper()
    parts = []
    for i, word in enumerate(re.split(r"\s+", alias)):
        sub = [re.escape(piece) for piece in word.split("-")]
        parts.append(r"[\s-]?".join(sub) if len(sub) > 1 else sub[0])
    body = r"[\s-]+".join(parts)
    return _BOUNDARY_BEFORE + body + _BOUNDARY_AFTER, case_sensitive


def _evidence_line(text: str, start: int, end: int, max_len: int = 180) -> str:
    line_start = text.rfind("\n", 0, start) + 1
    line_end = text.find("\n", end)
    if line_end == -1:
        line_end = len(text)
    line = text[line_start:line_end].strip(" \t-*•")
    if len(line) > max_len:
        # centre the window on the match
        rel = start - line_start
        lo = max(0, rel - max_len // 2)
        line = ("…" if lo > 0 else "") + line[lo : lo + max_len].strip() + "…"
    return line


class SkillTaxonomy:
    """In-memory taxonomy with compiled matchers."""

    def __init__(self, data: dict):
        self.version: str = data.get("version", "unknown")
        self.categories: list[str] = [c["name"] for c in data.get("categories", [])]
        self.group_labels: dict[str, str] = dict(data.get("groups", {}))
        self.skills: dict[str, Skill] = {}
        for raw in data["skills"]:
            skill = Skill(
                name=raw["name"],
                category=raw["category"],
                aliases=tuple(raw.get("aliases", [])),
                patterns=tuple(raw.get("patterns", [])),
                groups=tuple(raw.get("groups", [])),
                implies=tuple(raw.get("implies", [])),
                match_name=raw.get("match_name", True),
            )
            if skill.name in self.skills:
                raise ValueError(f"Duplicate skill in taxonomy: {skill.name}")
            self.skills[skill.name] = skill
        self._validate()
        self._lookup = self._build_lookup()
        self._matchers = {name: self._compile(skill) for name, skill in self.skills.items()}
        self._group_members: dict[str, set[str]] = {}
        for skill in self.skills.values():
            for g in skill.groups:
                self._group_members.setdefault(g, set()).add(skill.name)

    # ------------------------------------------------------------------ setup
    def _validate(self) -> None:
        for skill in self.skills.values():
            for target in skill.implies:
                if target not in self.skills:
                    raise ValueError(f"{skill.name} implies unknown skill {target!r}")
            for g in skill.groups:
                if g not in self.group_labels:
                    raise ValueError(f"{skill.name} references unknown group {g!r}")
            if self.categories and skill.category not in self.categories:
                raise ValueError(f"{skill.name} has unknown category {skill.category!r}")

    def _build_lookup(self) -> dict[str, str]:
        lookup: dict[str, str] = {}
        for skill in self.skills.values():
            lookup.setdefault(skill.name.lower(), skill.name)
        for skill in self.skills.values():
            for alias in skill.aliases:
                lookup.setdefault(alias.lower(), skill.name)
        return lookup

    @staticmethod
    def _compile(skill: Skill) -> re.Pattern:
        literals = list(skill.aliases)
        if skill.match_name:
            literals.insert(0, skill.name)
        ci, cs = [], []
        for alias in literals:
            rx, sensitive = _alias_to_regex(alias)
            (cs if sensitive else ci).append(rx)
        cs.extend(skill.patterns)
        branches = []
        if ci:
            branches.append("(?i:" + "|".join(ci) + ")")
        branches.extend(f"(?:{p})" for p in cs)
        return re.compile("|".join(branches) if branches else r"(?!x)x", re.MULTILINE)

    # ---------------------------------------------------------------- queries
    def resolve(self, text: str) -> str | None:
        """Map a user-entered skill name/alias to its canonical name."""
        return self._lookup.get(text.strip().lower())

    def category_of(self, name: str) -> str:
        skill = self.skills.get(name)
        return skill.category if skill else CUSTOM_CATEGORY

    def substitutes(self, name: str) -> set[str]:
        """Skills sharing a substitution group with ``name`` (excluding itself)."""
        skill = self.skills.get(name)
        if not skill:
            return set()
        out: set[str] = set()
        for g in skill.groups:
            out |= self._group_members.get(g, set())
        out.discard(name)
        return out

    def shared_group_label(self, a: str, b: str) -> str | None:
        sa, sb = self.skills.get(a), self.skills.get(b)
        if not sa or not sb:
            return None
        for g in sa.groups:
            if g in sb.groups:
                return self.group_labels.get(g, g)
        return None

    def implied_closure(self, names: set[str] | list[str]) -> dict[str, str]:
        """Skills implied (transitively) by ``names`` but not in it.

        Returns ``{implied_skill: source_skill}``.
        """
        present = set(names)
        implied: dict[str, str] = {}
        queue = deque((n, n) for n in present if n in self.skills)
        while queue:
            current, source = queue.popleft()
            for target in self.skills[current].implies:
                if target in present or target in implied:
                    continue
                implied[target] = source
                queue.append((target, source))
        return implied

    def find(self, text: str, max_evidence: int = 3) -> dict[str, SkillMention]:
        """Detect taxonomy skills in ``text``. Returns ``{skill_name: SkillMention}``."""
        found: dict[str, SkillMention] = {}
        if not text:
            return found
        spans: dict[str, list[tuple[int, int]]] = {}
        for name, matcher in self._matchers.items():
            hits = [(m.start(), m.end()) for m in matcher.finditer(text) if m.end() > m.start()]
            if hits:
                spans[name] = hits
        # Drop hits nested inside a longer hit of a *different* skill, e.g.
        # "classification" inside "text classification" or "GitHub" inside
        # "GitHub Actions" - the longer, more specific match wins.
        all_spans = [(s, e, n) for n, hs in spans.items() for s, e in hs]
        for name, hits in spans.items():
            kept = [
                (s, e) for s, e in hits
                if not any(o != name and os_ <= s and e <= oe and (oe - os_) > (e - s) for os_, oe, o in all_spans)
            ]
            if not kept:
                continue
            mention = SkillMention(skill=name, category=self.skills[name].category, count=len(kept))
            for s, e in kept:
                if len(mention.evidence) >= max_evidence:
                    break
                line = _evidence_line(text, s, e)
                if line and line not in mention.evidence:
                    mention.evidence.append(line)
            found[name] = mention
        return found

    def names_by_category(self) -> dict[str, list[str]]:
        out: dict[str, list[str]] = {c: [] for c in self.categories}
        for skill in self.skills.values():
            out.setdefault(skill.category, []).append(skill.name)
        return out


@lru_cache(maxsize=4)
def _load_cached(path_str: str) -> SkillTaxonomy:
    with open(path_str, encoding="utf-8") as fh:
        return SkillTaxonomy(json.load(fh))


def load_taxonomy(path: Path | str = TAXONOMY_PATH) -> SkillTaxonomy:
    return _load_cached(str(Path(path).resolve()))
