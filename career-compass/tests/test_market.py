import numpy as np
import pandas as pd
import pytest

from career_compass import market


@pytest.fixture(scope="module")
def data():
    df = market.load_postings()
    return df, market.extract_posting_skills(df)


def test_load_and_extract(data):
    df, long = data
    assert len(df) > 1000
    assert {"posting_id", "skill", "category", "month", "role"} <= set(long.columns)
    assert long.duplicated(["posting_id", "skill"]).sum() == 0


def test_skill_share_bounds(data):
    df, long = data
    share = market.skill_share(df, long)
    assert share["share"].between(0, 1).all()
    assert share.iloc[0]["skill"] == "Python"


def test_trend_signs_match_generator_assumptions(data):
    df, long = data
    tt = market.trend_table(df, long).set_index("skill")
    assert tt.loc["Large Language Models", "slope_pp_per_year"] > 0
    assert tt.loc["Retrieval-Augmented Generation", "slope_pp_per_year"] > 0
    nlp_role = market.trend_table(df, long, role="Data Engineer").set_index("skill")
    assert nlp_role.loc["Hadoop", "slope_pp_per_year"] < 0


def test_quarterly_share_shape(data):
    df, long = data
    q = market.monthly_skill_share(df, long, ["Python", "dbt"], freq="Q")
    assert set(q.columns) == {"period", "skill", "share"}
    assert q["share"].between(0, 1).all()
    assert q["period"].nunique() == 16      # 2023Q1 .. 2026Q4


def test_cooccurrence_diagonal_is_one(data):
    _, long = data
    co = market.cooccurrence(long, ["Python", "SQL", "Docker"])
    assert np.allclose(np.diag(co.values), 1.0)


def test_clustering(data):
    df, long = data
    out = market.cluster_postings(df, long, k_range=range(3, 6))
    assert out["k"] in (3, 4, 5)
    assert sum(p["size"] for p in out["profiles"]) == len(df)


def test_validate_rejects_missing_columns():
    with pytest.raises(ValueError, match="missing required columns"):
        market.validate_postings(pd.DataFrame({"posting_id": [1]}))
