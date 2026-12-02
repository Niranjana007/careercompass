# Scoring method

This document specifies exactly how Career Compass turns a resume and a job description into a compatibility score. Every number referenced here is defined in [`career_compass/config.py`](../career_compass/config.py). The implementation is in [`career_compass/matching.py`](../career_compass/matching.py).

> **What the score is, and isn't.** It's a weighted similarity indicator between a confirmed resume profile and a confirmed set of job requirements. The weights are a transparent design choice. They were not fitted to hiring outcomes, and the score must not be read as the probability of being shortlisted or hired.

## 1. Inputs

Both inputs are reviewed and corrected by the user before scoring:

- **Resume profile:** a set of skills (canonical taxonomy names, or custom names the user added), years of experience, and highest education level.
- **Job requirements:** a set of required skills, a set of preferred skills, minimum years (optional) and minimum education level (optional).
- **Both full texts:** used only for the text-similarity component and the evidence map.

## 2. Skill matching

For each job-description skill *s*, the first rule that applies gives its status:

| Status | Rule | Credit |
|---|---|---:|
| **matched** | *s* (or a case-insensitive equal custom name) is in the resume skills | 1.0 |
| **inferred** | *s* is implied, transitively, by a resume skill through the taxonomy's `implies` links, e.g. PostgreSQL → SQL, PySpark → Apache Spark and Python, Prompt Engineering → Large Language Models → NLP | 1.0 |
| **partial** | a resume skill (or inferred skill) shares a substitution **group** with *s*, e.g. TensorFlow ↔ PyTorch, Tableau ↔ Power BI, AWS ↔ Azure ↔ GCP | 0.5 |
| **missing** | none of the above | 0.0 |

**Why inferred gets full credit:** a resume that says "PostgreSQL" rarely also says "SQL". Without inference, the most specific evidence would be penalised.
**Why partial gets half credit:** transferable experience is real, but tool-specific knowledge still has to be learned. If the job's required skill is matched only partially, the gap stays visible as a priority-2 learning item.

Substitution groups and implications are listed in [`data/reference/skills_taxonomy.json`](../data/reference/skills_taxonomy.json) (`groups`, `implies`).

## 3. Components

Each component is a value from 0 to 100.

| Key | Weight *wᵢ* | Value |
|---|---:|---|
| `required_skills` | 0.45 | 100 × Σ credit(required) ÷ #required |
| `preferred_skills` | 0.15 | 100 × Σ credit(preferred) ÷ #preferred |
| `experience` | 0.15 | 100 × min(1, candidate years ÷ required years). 0 if no experience is detected. |
| `education` | 0.10 | 100 if candidate level ≥ required; 50 if exactly one level below; otherwise 0. Levels: Diploma/Associate 1 < Bachelor's 2 < Master's 3 < Doctorate 4. |
| `text_similarity` | 0.15 | 100 × clip((cos − lo) ÷ (hi − lo), 0, 1) |

**Not applicable:** a component is *excluded* when it can't be computed: no required skills, no preferred skills, no stated years, or no stated degree. Text similarity is always available.

## 4. Aggregation

Let *A* be the set of applicable components. The weights are renormalised so they still sum to 1:

```
w'ᵢ = wᵢ / Σ_{j∈A} wⱼ            for i ∈ A
score = Σ_{i∈A} w'ᵢ · valueᵢ     (0-100, rounded to 0.1)
```

Renormalising (rather than treating a missing component as 0 or 100) means a job description that doesn't mention experience neither penalises nor rewards the candidate on experience.

**Bands** (labels only): ≥ 75 *Strong alignment* · ≥ 55 *Good alignment* · ≥ 35 *Partial alignment* · < 35 *Limited alignment*.

## 5. Text similarity

Two interchangeable backends ([`semantic.py`](../career_compass/semantic.py)):

| Backend | Method | Rescaling bounds (lo, hi) |
|---|---|---|
| `tfidf` (default/fallback) | TF-IDF over unigrams and bigrams, English stop words removed, sublinear TF. Fitted on the two documents plus the synthetic job descriptions as a reference corpus, so IDF weights are meaningful. Cosine similarity. | (0.02, 0.20) |
| `embedding` (optional) | `all-MiniLM-L6-v2` sentence embeddings. Long documents are split into chunks of about 120 words, embedded, mean-pooled and L2-normalised. Cosine similarity. | (0.20, 0.75) |

Raw cosine values from the two backends are on very different scales, hence separate bounds.

- **TF-IDF bounds** come from the synthetic evaluation ([EVALUATION.md](EVALUATION.md)). The median similarity of a resume to *other* roles' job descriptions is ≈ 0.04, which maps to ≈ 11/100. The 95th percentile for *own-role* pairs is ≈ 0.18, which maps to ≈ 89/100.
- **Embedding bounds** are a starting point and **have not been validated** in this repository, because the model couldn't be downloaded in the build environment. Re-run `scripts/evaluate.py` with the model available and adjust.

Text similarity carries only 15% of the weight because lexical and semantic similarity reward vocabulary overlap, and that can be gamed by keyword stuffing.

## 6. Evidence map (not part of the score)

Each job-description requirement or responsibility line is compared with every resume line of at least 4 words using the active backend. The best match is reported, and it counts as *supported* if its similarity is ≥ 0.10 (TF-IDF) or ≥ 0.35 (embeddings). This helps the user see which requirements their resume doesn't address, and it's displayed alongside a reminder never to add experience they don't have.

## 7. Worked example

Synthetic resume `R14_data_analyst_junior` against synthetic job description `JD03_data_analyst_mid`, using the TF-IDF backend. The numbers below were produced by the code, not invented.

**Skill matching:** 10 required skills: 7 matched, Statistics *inferred* from A/B Testing, Power BI *partial* (the candidate has another BI tool from the same group), Data Cleaning *missing*. 4 preferred skills: Tableau matched; Pandas, BigQuery and DAX missing.

| Component | Value | Weight used | Contribution | Calculation |
|---|---:|---:|---:|---|
| Required skills | 85.0 | 0.45 | 38.25 | (7 + 1 + 0.5 + 0) ÷ 10 |
| Preferred skills | 25.0 | 0.15 | 3.75 | (1 + 0 + 0 + 0) ÷ 4 |
| Experience | 45.0 | 0.15 | 6.75 | 1.8 years ÷ 4 years required |
| Education | 100.0 | 0.10 | 10.00 | Bachelor's ≥ Bachelor's |
| Text similarity | 41.7 | 0.15 | 6.26 | cos = 0.095 → (0.095 − 0.02) ÷ 0.18 |
| **Total** | | 1.00 | **65.0** | *Good alignment* |

All five components apply here, so the base weights are used unchanged. Learning priorities, in order:
1. Data Cleaning (required, missing)
2. Power BI (required, partial: builds on the related BI tool)
3. BigQuery, DAX, Pandas (preferred, missing)

## 8. Known weaknesses of the method

- Every skill in a tier counts equally. "SQL" and "Jira" weigh the same if both are required.
- Skill presence isn't skill depth: one mention counts the same as five years of daily use. The UI separates *demonstrated* skills (mentioned in experience or projects) from *listed-only* skills, but the score doesn't use this distinction.
- Experience is total professional time, not time relevant to the role.
- Bands and bounds are heuristics. Changing them changes labels, not the underlying evidence. That's why the UI always shows the component breakdown next to the number.
