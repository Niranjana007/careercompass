"""Job-market skill-trend analysis on dated job postings.

The bundled dataset (data/synthetic/job_postings.csv) is SYNTHETIC: its trends
are assumptions written into the generator, so any "trend" found here describes
the generator, not the real labour market. The same functions work on a real,
properly licensed postings file with the columns:

    posting_id, posted_date, role, title, description   (+ optional seniority, location, company)

Skills are extracted from each description with the same taxonomy matcher used
for resumes, so the analysis exercises the real extraction pipeline.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

from .config import SYNTHETIC_POSTINGS_CSV
from .taxonomy import SkillTaxonomy, load_taxonomy

REQUIRED_COLUMNS = {"posting_id", "posted_date", "role", "description"}


def load_postings(path=SYNTHETIC_POSTINGS_CSV) -> pd.DataFrame:
    df = pd.read_csv(path)
    return validate_postings(df)


def validate_postings(df: pd.DataFrame) -> pd.DataFrame:
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Postings file is missing required columns: {', '.join(sorted(missing))}")
    df = df.copy()
    df["posted_date"] = pd.to_datetime(df["posted_date"], errors="coerce")
    df = df.dropna(subset=["posted_date", "description"]).drop_duplicates(subset=["posting_id"])
    df["month"] = df["posted_date"].dt.to_period("M").dt.to_timestamp()
    return df.reset_index(drop=True)


def extract_posting_skills(df: pd.DataFrame, taxonomy: SkillTaxonomy | None = None) -> pd.DataFrame:
    """Long table: one row per (posting, skill)."""
    taxonomy = taxonomy or load_taxonomy()
    rows = []
    for pid, desc in zip(df["posting_id"], df["description"]):
        for name, mention in taxonomy.find(str(desc), max_evidence=0).items():
            rows.append((pid, name, mention.category))
    long = pd.DataFrame(rows, columns=["posting_id", "skill", "category"])
    return long.merge(df[["posting_id", "month", "role"]], on="posting_id", how="left")


def skill_share(df: pd.DataFrame, long: pd.DataFrame, role: str | None = None) -> pd.DataFrame:
    """Share of postings mentioning each skill (overall), sorted descending."""
    base = df if role is None else df[df["role"] == role]
    sub = long[long["posting_id"].isin(base["posting_id"])]
    counts = sub.groupby(["skill", "category"])["posting_id"].nunique().rename("postings").reset_index()
    counts["share"] = counts["postings"] / max(len(base), 1)
    return counts.sort_values("share", ascending=False).reset_index(drop=True)


def monthly_skill_share(df: pd.DataFrame, long: pd.DataFrame, skills: list[str], role: str | None = None,
                        freq: str = "Q") -> pd.DataFrame:
    """Share of postings per period that mention each skill. ``freq``: 'M' or 'Q'."""
    base = df if role is None else df[df["role"] == role]
    period = base["posted_date"].dt.to_period(freq).dt.to_timestamp()
    totals = period.value_counts().sort_index()
    sub = long[long["posting_id"].isin(base["posting_id"]) & long["skill"].isin(skills)].copy()
    sub["period"] = sub["posting_id"].map(dict(zip(base["posting_id"], period)))
    counts = sub.groupby(["period", "skill"])["posting_id"].nunique().unstack(fill_value=0)
    counts = counts.reindex(index=totals.index, columns=skills, fill_value=0)
    share = counts.div(totals, axis=0)
    share.index.name = "period"
    share.columns.name = None
    return share.reset_index().melt(id_vars="period", var_name="skill", value_name="share")


def trend_table(df: pd.DataFrame, long: pd.DataFrame, role: str | None = None, min_share: float = 0.03) -> pd.DataFrame:
    """Linear trend of monthly share per skill (percentage points per year).

    A simple least-squares slope over monthly shares; descriptive only (no
    significance testing, and monthly shares are noisy for small samples).
    """
    base = df if role is None else df[df["role"] == role]
    months = sorted(base["month"].unique())
    if len(months) < 6:
        return pd.DataFrame(columns=["skill", "category", "first_6m_share", "last_6m_share", "slope_pp_per_year"])
    totals = base.groupby("month")["posting_id"].nunique().reindex(months)
    sub = long[long["posting_id"].isin(base["posting_id"])]
    counts = sub.groupby(["month", "skill"])["posting_id"].nunique().unstack(fill_value=0).reindex(months, fill_value=0)
    shares = counts.div(totals.values, axis=0)
    x = (np.arange(len(months)) / 12.0)
    rows = []
    cats = long.drop_duplicates("skill").set_index("skill")["category"]
    for skill in shares.columns:
        y = shares[skill].values
        if y.mean() < min_share and y[-6:].mean() < min_share:
            continue
        slope = np.polyfit(x, y, 1)[0]
        rows.append({"skill": skill, "category": cats.get(skill, ""), "first_6m_share": y[:6].mean(),
                     "last_6m_share": y[-6:].mean(), "slope_pp_per_year": slope * 100})
    out = pd.DataFrame(rows)
    return out.sort_values("slope_pp_per_year", ascending=False).reset_index(drop=True) if len(out) else out


def cooccurrence(long: pd.DataFrame, skills: list[str]) -> pd.DataFrame:
    """Fraction of postings mentioning skill A that also mention skill B."""
    sub = long[long["skill"].isin(skills)]
    matrix = pd.crosstab(sub["posting_id"], sub["skill"]).clip(upper=1)
    matrix = matrix.reindex(columns=skills, fill_value=0)
    co = matrix.T.dot(matrix)
    diag = np.diag(co).astype(float)
    with np.errstate(divide="ignore", invalid="ignore"):
        cond = co.div(np.where(diag == 0, np.nan, diag), axis=0)
    return cond


def cluster_postings(df: pd.DataFrame, long: pd.DataFrame, k_range=range(3, 11), top_n_skills: int = 60,
                     random_state: int = 42) -> dict:
    """Cluster postings by their binary skill profile (k-means, k chosen by silhouette).

    Returns a dict with the chosen k, silhouette per k, cluster labels per
    posting and a profile (top skills, dominant roles) per cluster.
    """
    top = long["skill"].value_counts().head(top_n_skills).index
    X = pd.crosstab(long["posting_id"], long["skill"]).clip(upper=1).reindex(columns=top, fill_value=0)
    X = X.reindex(df["posting_id"], fill_value=0)
    Xv = X.values.astype(float)
    sil = {}
    models = {}
    rng_sample = np.random.default_rng(random_state)
    sample_idx = rng_sample.choice(len(Xv), size=min(len(Xv), 1500), replace=False)
    for k in k_range:
        if k >= len(Xv):
            break
        km = KMeans(n_clusters=k, n_init=10, random_state=random_state).fit(Xv)
        sil[k] = float(silhouette_score(Xv[sample_idx], km.labels_[sample_idx]))
        models[k] = km
    best_k = max(sil, key=sil.get)
    labels = models[best_k].labels_
    profiles = []
    for c in range(best_k):
        mask = labels == c
        prevalence = X[mask].mean().sort_values(ascending=False)
        roles = df.loc[mask, "role"].value_counts(normalize=True).head(3)
        profiles.append({
            "cluster": c,
            "size": int(mask.sum()),
            "top_skills": [f"{s} ({p:.0%})" for s, p in prevalence.head(8).items()],
            "dominant_roles": [f"{r} ({p:.0%})" for r, p in roles.items()],
        })
    profiles.sort(key=lambda p: -p["size"])
    return {"k": best_k, "silhouette": sil, "labels": pd.Series(labels, index=df["posting_id"]), "profiles": profiles}
