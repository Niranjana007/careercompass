# Career Compass

**AI-powered resume analysis and career intelligence.** Career Compass extracts structured information from a resume, analyses a job description, scores how well they align using a transparent, documented method, and turns skill gaps into prioritised learning suggestions.

> The compatibility score is an application-specific **similarity indicator**, not a probability of being hired. All sample data in this repository is **synthetic** (fictional). See [Responsible use](docs/RESPONSIBLE_USE.md).

> 👋 **New here, or not technical?** Start with **[Career Compass: Explained Simply](docs/SIMPLE_GUIDE.md)**. It covers what the app does, how to start it, what "synthetic data" and "deploy" mean, and a word dictionary, all in plain language.

Project 03 of the *Data Science & AI Portfolio*. It demonstrates applied NLP (information extraction, text similarity), machine-learning-adjacent methods (TF-IDF, sentence embeddings, clustering), explainable scoring, evaluation design, and turning analysis into usable software.

---

## Features

| Module | What it does |
|---|---|
| **Resume upload** | Reads PDF (PyMuPDF), DOCX including tables (python-docx), TXT/MD. The extracted text is shown for review and editing before analysis. |
| **Information extraction** | Name, contact (display only), sections, education (degree level and field), experience (date ranges with overlaps merged), certifications, projects, and **skills with the line of text that triggered each one**. |
| **Job description analysis** | Required vs preferred skills (from section headers and cue words like "nice to have" or "a plus"), minimum years, minimum degree, responsibilities. |
| **Resume-to-job matching** | Weighted score from 5 components, each shown with its calculation. Skill matches are *matched*, *inferred* (PostgreSQL → SQL), *partial* (TensorFlow for PyTorch) or *missing*. |
| **Skill-gap analysis** | Gaps in 4 priority tiers: required-missing → required-partial → preferred-missing → preferred-partial. |
| **Career recommendations** | Focus topics, a portfolio-project idea and official or free resources for each gap, from a curated reference file. |
| **Evidence map** | For each job requirement line, the closest resume line and its similarity. Shows requirements your resume doesn't clearly address. |
| **Role comparison** | Scores one profile against many job descriptions, with a coverage heatmap and recurring-gap ranking. |
| **Career dashboard** | Skill distribution (demonstrated vs only listed), saved-analysis history, and a learning plan with progress tracking. |
| **Skill market trends** | Skill demand share, trend slopes, co-occurrence and k-means role clusters over dated postings (synthetic by default; you can upload your own CSV). |
| **Reports** | Career readiness report as Markdown and PDF (contact details are left out). |
| **Privacy controls** | Resume text is never written to disk. You can export all saved data or delete it permanently. Streamlit telemetry is off. |

## Quick start

> 📘 **Setting up on another laptop?** Follow **[Career_Compass_Setup_Architecture_Publishing_Guide.pdf](Career_Compass_Setup_Architecture_Publishing_Guide.pdf)**: zip transfer, step-by-step installation, architecture diagrams and publishing steps. On Windows, unzip to a short path such as `C:\career-compass`, double-click **`setup_windows.bat`** once, then **`run_app.bat`**. On macOS or Linux, run `bash setup_mac_linux.sh`, then `bash run_app.sh`.

Requires **Python 3.10+** (developed on 3.14, Windows 11).

```bash
cd career-compass
python -m venv .venv
# Windows:  .venv\Scripts\activate        macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Open the URL Streamlit prints (usually http://localhost:8501). No resume handy? Every page offers **synthetic samples**.

### Optional: semantic (embedding) similarity

By default, text similarity uses **TF-IDF**. To use sentence embeddings (`all-MiniLM-L6-v2`), which capture meaning beyond exact words:

```bash
pip install -r requirements-embeddings.txt      # installs sentence-transformers + PyTorch (large)
python scripts/download_embedding_model.py      # one-time model download
```

The app never downloads models on its own. It uses embeddings only if the model is already cached locally, and otherwise falls back to TF-IDF. The sidebar shows which method is active. If your network blocks the Hugging Face CDN, see the notes in [`scripts/download_embedding_model.py`](scripts/download_embedding_model.py).

## Using the app

1. **Resume Analysis** – upload, paste, or load a synthetic sample. Click **Extract information**, review the detected skills, experience and education, fix anything wrong, then click **Confirm profile**.
2. **Job Match & Gaps** – paste, upload or load a job description, then click **Analyse job description**. Check the required and preferred classification, then click **Run match**. You'll see the score with its full breakdown, the skill comparison, learning priorities, strengths and evidence map. From there you can save the analysis, add gaps to your learning plan, and download the report.
3. **Role Comparison** – score your profile against several job descriptions at once.
4. **Career Dashboard** – skill profile, saved analyses, learning-plan tracking, and data export or deletion.
5. **Skill Market Trends** – demand, trends, co-occurrence and clusters.

Full walkthrough: [docs/USER_GUIDE.md](docs/USER_GUIDE.md).

## How the score works

| Component | Weight | Calculation |
|---|---:|---|
| Required skills | 45% | Σ credit ÷ number of required skills |
| Preferred skills | 15% | Σ credit ÷ number of preferred skills |
| Experience | 15% | min(1, your years ÷ required years) |
| Education | 10% | 1 if you meet the level · 0.5 if one level below · else 0 |
| Text similarity | 15% | Cosine similarity, rescaled to 0–100 between documented bounds |

Credit per skill: matched 1 · inferred 1 · partial 0.5 · missing 0. If the job description doesn't specify a component (for example no years requirement), that component is excluded and the remaining weights are renormalised. The weights are a design choice, not learned from hiring outcomes, and all of them live in [`career_compass/config.py`](career_compass/config.py).

Formulas, a worked example and the rationale are in [docs/SCORING_METHOD.md](docs/SCORING_METHOD.md).

## Evaluation (synthetic data)

[`scripts/evaluate.py`](scripts/evaluate.py) measures the pipeline against the generator's ground-truth labels and writes [docs/EVALUATION.md](docs/EVALUATION.md). Latest run (TF-IDF backend):

| Measure | Result |
|---|---:|
| Resume skill extraction F1 (14 resumes, 175 labelled skills) | 1.000 |
| Years of experience, mean absolute error | 0.0 years |
| Job description skill extraction precision / recall (16 JDs) | 0.969 / 1.000 |
| Required vs preferred classification accuracy | 1.000 |
| Resume ranks own-role job description first (top-1) | 14 / 14 |
| Mean score: own role vs other roles | 78.8 vs 37.6 |

**These numbers are optimistic by construction.** The synthetic documents were generated from the same taxonomy the extractor uses, so they show that the pipeline works as designed, not how accurate it is on real resumes. A real-world evaluation needs a labelled sample of real, consented, anonymised documents. The embedding backend could not be evaluated in the build environment (model download blocked by the network). See [docs/EVALUATION.md](docs/EVALUATION.md).

## Project structure

```
career-compass/
├── app.py                       Streamlit entry point (navigation, sidebar)
├── app_pages/                   One file per page (home, resume, job_match, compare, dashboard, market, about)
├── career_compass/              Core library (no Streamlit dependency except ui/)
│   ├── config.py                Paths, score weights, thresholds - the single source of tunable numbers
│   ├── parsing.py               PDF / DOCX / TXT text extraction and normalisation
│   ├── textutils.py             Section segmentation, degrees, date ranges, year requirements
│   ├── taxonomy.py              Skill taxonomy loading and evidence-preserving skill detection
│   ├── resume_extraction.py     ResumeProfile and resume information extraction
│   ├── jd_analysis.py           JobRequirements and job-description analysis
│   ├── semantic.py              TF-IDF and sentence-embedding similarity backends
│   ├── matching.py              Skill matching + explainable compatibility score + evidence map
│   ├── recommendations.py       Gap prioritisation and learning recommendations
│   ├── report.py                Markdown and PDF career readiness reports
│   ├── storage.py               SQLite persistence (privacy-preserving), export, deletion
│   ├── market.py                Skill-demand trends, co-occurrence, k-means clustering
│   └── ui/                      Streamlit session state and Plotly chart builders
├── data/
│   ├── README.md                Data card (provenance, schemas, regeneration)
│   ├── reference/               Hand-written taxonomy (185 skills) and learning paths
│   └── synthetic/               SYNTHETIC resumes, job descriptions, postings, ground truth
├── scripts/
│   ├── generate_synthetic_data.py   Deterministic synthetic data generator (seed 42)
│   ├── evaluate.py                  Evaluation → evaluation/results.json + docs/EVALUATION.md
│   └── download_embedding_model.py  Optional one-time embedding model download
├── tests/                       pytest suite: unit tests + Streamlit AppTest UI smoke tests
├── docs/                        Architecture, scoring method, user guide, responsible use, evaluation
└── evaluation/results.json      Latest evaluation output
```

## Development

```bash
pip install -r requirements-dev.txt
python -m pytest                          # 117 tests, ~35 s; forces the TF-IDF backend
python scripts/generate_synthetic_data.py # regenerate synthetic data (deterministic)
python scripts/evaluate.py                # re-run evaluation and rewrite docs/EVALUATION.md
```

- **Add or fix a skill:** edit [`data/reference/skills_taxonomy.json`](data/reference/skills_taxonomy.json). The loader validates categories, groups and `implies` links, and `tests/test_taxonomy.py` has false-positive guards worth extending.
- **Add learning guidance:** edit [`data/reference/learning_paths.json`](data/reference/learning_paths.json). A test checks that every entry refers to a known skill.
- **Change the weights:** edit `SCORE_WEIGHTS` in [`career_compass/config.py`](career_compass/config.py), then update `docs/SCORING_METHOD.md`.

Architecture and design decisions: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Technology

Python · Streamlit · pandas · NumPy · scikit-learn (TF-IDF, cosine similarity, k-means, silhouette) · Sentence-Transformers (optional) · PyMuPDF · python-docx · fpdf2 · Plotly · SQLite · pytest.

The blueprint listed spaCy for skill identification. This implementation uses a curated taxonomy with compiled, boundary-aware regular expressions instead, because it's deterministic, gives line-level evidence for every skill, and needs no model download. The trade-offs are explained in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md#design-decisions).

## Limitations

- Parsing can fail on multi-column layouts, text inside images, and scanned PDFs (there's no OCR). Users can correct the extracted text.
- Skills phrased unusually, or missing from the taxonomy, aren't detected until the user adds them.
- Job descriptions are often ambiguous about what's truly required.
- The score ignores seniority signals, depth of expertise, achievements and domain fit.
- Market trends in the bundled data are assumptions built into the generator, not real labour-market facts.

More in [docs/RESPONSIBLE_USE.md](docs/RESPONSIBLE_USE.md).

## License

No license has been chosen yet. Add one (for example MIT) before publishing the repository.
