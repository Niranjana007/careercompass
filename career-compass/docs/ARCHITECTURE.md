# Architecture

## Overview

Career Compass is a single-process Streamlit application on top of a plain-Python core library. The library (`career_compass/`) has no Streamlit dependency except the `ui/` subpackage, so every analytical step can be unit-tested and reused, for example behind a FastAPI service.

```mermaid
flowchart LR
    subgraph Input
        R[Resume file / text] --> P[parsing.py<br/>PDF · DOCX · TXT]
        J[Job description] --> P
    end
    P --> RV{{User reviews<br/>and edits text}}
    RV --> RE[resume_extraction.py<br/>ResumeProfile]
    RV --> JA[jd_analysis.py<br/>JobRequirements]
    T[(taxonomy.py<br/>skills_taxonomy.json)] --> RE
    T --> JA
    RE --> C1{{User confirms<br/>profile}}
    JA --> C2{{User confirms<br/>requirements}}
    C1 --> M[matching.py<br/>skill matching + score + evidence map]
    C2 --> M
    S[semantic.py<br/>TF-IDF or embeddings] --> M
    M --> G[recommendations.py<br/>gap tiers + learning paths]
    LP[(learning_paths.json)] --> G
    M --> REP[report.py<br/>Markdown · PDF]
    G --> REP
    M --> DB[(storage.py<br/>SQLite - derived data only)]
    G --> DB
    PO[(job_postings.csv)] --> MK[market.py<br/>shares · trends · co-occurrence · k-means]
    T --> MK
```

## Modules

| Module | Responsibility | Key types / functions |
|---|---|---|
| `config.py` | Paths and **all tunable numbers** (weights, credits, bounds, thresholds, bands) | `SCORE_WEIGHTS`, `MATCH_CREDIT`, `SIMILARITY_BOUNDS` |
| `parsing.py` | Bytes → normalised text; friendly `ParsingError`s | `extract_text`, `normalize_text` |
| `textutils.py` | Header-based section segmentation; degree levels; fields of study; date ranges and merging; "X years" phrases | `segment_sections`, `find_date_ranges`, `merged_months`, `detect_degree` |
| `taxonomy.py` | Loads and validates the taxonomy; compiles one regex per skill; finds skills with evidence; resolves aliases; implication closure; substitution groups | `SkillTaxonomy.find`, `.implied_closure`, `.substitutes` |
| `resume_extraction.py` | Builds the editable `ResumeProfile` | `extract_profile` |
| `jd_analysis.py` | Builds the editable `JobRequirements` | `analyze_job_description` |
| `semantic.py` | Similarity backends with a common interface (`similarity`, `pairwise`) | `TfidfBackend`, `EmbeddingBackend`, `get_backend` |
| `matching.py` | Skill statuses, score components, aggregation, evidence map | `compute_match` → `MatchResult` |
| `recommendations.py` | Gap tiers and curated learning guidance | `recommend`, `prioritised_gaps`, `strengths` |
| `report.py` | Career readiness report | `build_markdown_report`, `build_pdf_report` |
| `storage.py` | SQLite persistence, redaction, export, deletion | `save_analysis`, `add_learning_items`, `export_all`, `delete_all_data` |
| `market.py` | Postings analysis | `skill_share`, `trend_table`, `cooccurrence`, `cluster_postings` |
| `ui/state.py`, `ui/charts.py` | Session-state helpers, cached resources, Plotly figures | |

All domain objects (`ResumeProfile`, `JobRequirements`, `MatchResult`) are dataclasses with `to_dict` and `from_dict`, so they round-trip through JSON for storage and tests.

## Application flow and state

`app.py` defines navigation (`st.navigation`) and the sidebar. Pages in `app_pages/` share state through `st.session_state`:

| Key | Set by | Cleared when |
|---|---|---|
| `resume_text`, `profile`, `profile_confirmed`, `profile_version` | Resume page | New resume loaded / *Clear this session* |
| `jd_text`, `jd`, `jd_version` | Job Match page | New JD loaded |
| `result`, `recs`, `saved_analysis_id` | *Run match* | Profile or JD changes (`clear_result`) |
| `comparison` | Role Comparison | Next *Compare* |
| `backend_choice` | Sidebar | Never (user preference) |

`*_version` counters are part of widget keys, so review forms reset when new data is extracted.

Heavy resources are cached with `st.cache_resource` (taxonomy, similarity backends) and `st.cache_data` (postings skill extraction, about 9 s for 1,422 postings on the first load; clustering).

## Persistence

SQLite at `storage/career_compass.db` (override with `CAREER_COMPASS_DB`). Two tables:

- `analyses(id, created_at, label, job_title, score, band, backend, profile_json, jd_json, result_json)`
- `learning_items(id, skill UNIQUE, category, tier, tier_label, status, notes, analysis_id → analyses ON DELETE SET NULL, created_at, updated_at)`

`profile_json` holds only skill names and categories, years of experience, education level and fields of study. `result_json` has every resume-quoted snippet removed (`_strip_resume_text`), and all remaining strings pass through `redact` (emails, phone numbers, profile URLs). The tests check that the database file contains neither the candidate's name, nor their email, nor a phrase unique to the resume.

## Design decisions

**Rule-based skill extraction instead of spaCy NER.** The blueprint suggested spaCy. Generic NER models don't recognise "skills" as an entity type, so a useful spaCy pipeline would still rely on a curated phrase list (`PhraseMatcher`) plus a downloaded language model. A curated taxonomy compiled to regular expressions gives the same coverage with:
- deterministic output, and the exact triggering line for every skill (explainability);
- no model download;
- explicit, testable guards for ambiguous names (`R`, `C`, `Go`, `Excel`, `Spark`), case-sensitive matching of short acronyms, and suppression of hits nested inside longer skills ("classification" inside "text classification").

The cost is recall on phrasing that isn't in the taxonomy. That's mitigated by user review (adding a skill takes one keystroke) and by the semantic evidence map.

**Editable intermediate representations.** Parsing and extraction will sometimes be wrong. Instead of hiding that, the UI makes the extracted text, profile and requirements editable, and the score uses only what the user confirmed. This follows the blueprint's "allow users to correct extracted information".

**Transparent weighted score instead of a learned model.** There are no outcome labels (hiring decisions), and training on them would raise fairness concerns anyway. A fixed, documented weighting with renormalisation is explainable and stable. Every component and its calculation is shown.

**Two similarity backends behind one interface.** TF-IDF works everywhere and is fast. Embeddings add semantic matching when available. The app never downloads a model implicitly (`local_files_only=True`). That's good for privacy and offline use, and it means behaviour doesn't change just because network access did.

**Synthetic data with ground truth.** The generator writes labels alongside every document, so extraction and ranking can be *measured* (`scripts/evaluate.py`) instead of asserted, while being honest that synthetic results are optimistic.

**Candidate segmentation was not implemented.** The blueprint lists "candidate segmentation: clustering, if justified". With one user's resume per session there's nothing to segment, so it wouldn't be justified. Clustering is applied where it makes sense instead: grouping job postings by skill profile on the Market Trends page.

## Extending

- **New skill:** add it to `skills_taxonomy.json` with `category`, `aliases`, optional `patterns` (case-sensitive regex), `groups`, `implies` and `match_name`. Run `pytest tests/test_taxonomy.py`. Then add a false-positive guard test if the name is ambiguous.
- **New learning guidance:** add it under `skills` in `learning_paths.json`. Only link official documentation or well-known free resources.
- **New similarity backend:** implement `name`, `label`, `similarity(a, b)` and `pairwise(list_a, list_b)`, add bounds to `SIMILARITY_BOUNDS` and `EVIDENCE_MIN_SIMILARITY`, and return it from `get_backend`.
- **REST API:** the core functions take and return plain dataclasses, so wrapping `extract_profile`, `analyze_job_description` and `compute_match` in FastAPI endpoints is straightforward.
