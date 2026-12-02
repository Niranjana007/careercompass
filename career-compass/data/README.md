# Data card

This folder contains two kinds of data. Keep them clearly separated.

| Folder | Type | Created by | Used for |
|---|---|---|---|
| `reference/` | **Curated reference data**, hand-written for this project | Author | Skill detection and learning recommendations (production logic) |
| `synthetic/` | **Synthetic demonstration data**, fully fictional | `scripts/generate_synthetic_data.py` | Samples in the UI, market-trend demo, tests, evaluation |

No real resumes, job descriptions, job postings or personal data are included.

---

## `reference/skills_taxonomy.json`

185 skills in 15 categories, with 24 substitution groups.

| Field | Meaning |
|---|---|
| `name` | Canonical skill name shown in the UI |
| `category` | One of `categories[].name` |
| `aliases` | Case-insensitive literal surface forms (e.g. `sklearn`, `k8s`). Short all-uppercase aliases (≤ 5 chars) are matched case-sensitively. |
| `patterns` | Optional case-sensitive regular expressions for ambiguous names (`R`, `C`, `Go`, `Excel`, `Spark`…) |
| `match_name` | `false` if the bare name is too ambiguous to match and only aliases/patterns should be used |
| `groups` | Substitution groups. Skills in the same group earn **partial** credit for each other (e.g. `dl_frameworks`: PyTorch, TensorFlow, Keras, JAX). |
| `implies` | Skills implied by this one, which earn **inferred** credit (e.g. PostgreSQL → SQL) |

The loader validates that every category, group and implied skill exists.

## `reference/learning_paths.json`

- **`skills`:** 91 skill-specific entries, each with `topics`, a `project` idea and `resources` (title plus optional URL).
- **`category_defaults`:** a generic template per category, used when a skill has no entry of its own.

Resource links point only to official documentation or widely used free references. Entries without a URL are named references only (e.g. a book). No learning-time estimates are given.

---

## `synthetic/` – generated, fictional data

Regenerate with:

```bash
python scripts/generate_synthetic_data.py
```

The generator is deterministic: seed `42`, and a fixed reference date of `2026-11-01` stands in for "Present". Re-running it reproduces identical files.

### `synthetic/resumes/`

14 resumes (`R01`–`R14`) across 8 roles and 4 seniority levels:
- strong fits;
- partial fits;
- two career switchers (R04 analyst → data scientist, R07 backend → data engineering);
- substitution cases (R13 has TensorFlow instead of PyTorch; R14 has Tableau instead of Power BI);
- a fresher.

Skills are written in varied surface forms (e.g. `sklearn`, `Postgres`, `k8s`) to exercise alias handling. Three resumes are also rendered to PDF and/or DOCX to test parsing:
- `R01` as PDF and DOCX
- `R03` as DOCX
- `R06` as PDF

Names are random combinations of common first and last names. Emails use the reserved `example.com` domain and phone numbers use the fictional `555-01xx` range. Companies and universities are invented.

### `synthetic/job_descriptions/`

16 job descriptions: 2 per role (mid and senior) for Data Scientist, Data Analyst, ML Engineer, Data Engineer, NLP Engineer, BI Developer, MLOps Engineer and Backend Developer (Python). Each has the following sections:
- About us
- What you'll do
- Requirements (years, degree, required skills)
- Nice to have (preferred skills)
- What we offer

### `synthetic/job_postings.csv`

1,422 dated postings from January 2023 to October 2026 (24–36 per month).

| Column | Description |
|---|---|
| `posting_id` | `P00001`… |
| `posted_date` | ISO date |
| `role` | One of the 8 role titles |
| `seniority` | Junior / Mid / Senior |
| `location`, `company` | Fictional company; city or Remote |
| `title` | Seniority + role |
| `min_years` | Stated minimum years (0 = not stated) |
| `description` | Short requirements text; this is what the app extracts skills from |
| `generated_skills` | `;`-separated skills the generator wrote, for transparency and checking |

**Built-in trend assumptions.** These aren't facts about the labour market. Role mix shifts over time, and the probability of selected skills changes linearly per role:
- **Rising:** Large Language Models, RAG, LangChain, Vector Databases, PyTorch, dbt, Databricks, Snowflake, Power BI.
- **Falling:** Hadoop, TensorFlow, Tableau.
- **Role mix:** the share of NLP and ML-engineering postings grows; backend and analyst shares shrink.

The Market Trends page recovers these trends from the text. That shows the analysis method works, and only that.

### `synthetic/ground_truth.json`

Labels for evaluation:
- **For each resume:** target role, level, fit type, the canonical skills written into it, years of experience, education level.
- **For each job description:** role, seniority, required and preferred skills, minimum years, education level.

Used by `scripts/evaluate.py` and summarised in `docs/EVALUATION.md`.

## Using real data

- **Resumes and job descriptions:** upload your own in the app. They aren't stored (see `docs/RESPONSIBLE_USE.md`).
- **Postings:** upload a CSV with at least `posting_id, posted_date, role, description` on the Market Trends page. Only use data you're licensed to analyse, and don't scrape sites in breach of their terms.
