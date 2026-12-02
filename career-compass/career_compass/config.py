"""Central configuration: paths, scoring weights and thresholds.

Every number that influences the compatibility score lives here so that the
scoring method is documented in one place (see docs/SCORING_METHOD.md).
"""
from __future__ import annotations

import os
from pathlib import Path

# --------------------------------------------------------------------------- #
# Paths
# --------------------------------------------------------------------------- #
PACKAGE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_DIR.parent
DATA_DIR = PROJECT_ROOT / "data"
REFERENCE_DIR = DATA_DIR / "reference"          # curated, hand-written reference data
SYNTHETIC_DIR = DATA_DIR / "synthetic"          # generated demonstration data
SYNTHETIC_RESUMES_DIR = SYNTHETIC_DIR / "resumes"
SYNTHETIC_JDS_DIR = SYNTHETIC_DIR / "job_descriptions"
SYNTHETIC_POSTINGS_CSV = SYNTHETIC_DIR / "job_postings.csv"
SYNTHETIC_GROUND_TRUTH = SYNTHETIC_DIR / "ground_truth.json"

TAXONOMY_PATH = REFERENCE_DIR / "skills_taxonomy.json"
LEARNING_PATHS_PATH = REFERENCE_DIR / "learning_paths.json"

# Local application database (analyses + learning plan). Never committed.
DB_PATH = Path(os.environ.get("CAREER_COMPASS_DB", PROJECT_ROOT / "storage" / "career_compass.db"))

# --------------------------------------------------------------------------- #
# Semantic similarity backend
# --------------------------------------------------------------------------- #
EMBEDDING_MODEL_NAME = os.environ.get("CAREER_COMPASS_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
# Set CAREER_COMPASS_DISABLE_EMBEDDINGS=1 to force the TF-IDF fallback
# (used by the test-suite for speed and determinism).
DISABLE_EMBEDDINGS = os.environ.get("CAREER_COMPASS_DISABLE_EMBEDDINGS", "0") == "1"

# Raw cosine similarities are rescaled linearly to 0-100 between these bounds
# and clipped. They are heuristics, not calibrated probabilities:
# * tfidf: chosen from the synthetic evaluation (docs/EVALUATION.md) - the lower
#   bound sits near the median similarity of resumes to *other* roles' job
#   descriptions (~0.04 -> ~10/100) and the upper bound near the 95th percentile
#   of own-role pairs (~0.18-0.20 -> ~100/100).
# * embedding: a starting point typical for all-MiniLM-L6-v2 document pairs; it
#   has NOT been validated in this repository's evaluation (the model could not
#   be downloaded in the build environment). Re-run scripts/evaluate.py with the
#   model available and adjust.
SIMILARITY_BOUNDS = {
    "embedding": (0.20, 0.75),
    "tfidf": (0.02, 0.20),
}

# --------------------------------------------------------------------------- #
# Compatibility score
# --------------------------------------------------------------------------- #
# Component weights (sum to 1.0). When a component cannot be computed (e.g. the
# job description states no experience requirement) it is dropped and the
# remaining weights are renormalised so they still sum to 1.0.
SCORE_WEIGHTS = {
    "required_skills": 0.45,
    "preferred_skills": 0.15,
    "experience": 0.15,
    "education": 0.10,
    "text_similarity": 0.15,
}

# Credit given per job-description skill.
MATCH_CREDIT = {
    "matched": 1.0,    # the exact skill (or an alias) appears in the resume
    "inferred": 1.0,   # implied by a more specific resume skill (e.g. PostgreSQL -> SQL)
    "partial": 0.5,    # a substitutable skill from the same group appears (e.g. TensorFlow for PyTorch)
    "missing": 0.0,
}

# Education fit: candidate level >= required -> 1.0; one level below -> 0.5; else 0.
EDUCATION_ONE_LEVEL_BELOW_CREDIT = 0.5

# Descriptive bands for the final score. These are labels for a similarity
# indicator, NOT predictions of hiring outcomes.
SCORE_BANDS = [
    (75, "Strong alignment"),
    (55, "Good alignment"),
    (35, "Partial alignment"),
    (0, "Limited alignment"),
]

# --------------------------------------------------------------------------- #
# Evidence map (requirement line -> best supporting resume line)
# --------------------------------------------------------------------------- #
EVIDENCE_MIN_SIMILARITY = {"embedding": 0.35, "tfidf": 0.10}


def score_band(score: float) -> str:
    for threshold, label in SCORE_BANDS:
        if score >= threshold:
            return label
    return SCORE_BANDS[-1][1]
