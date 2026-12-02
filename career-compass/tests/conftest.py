import os
import sys
from datetime import date
from pathlib import Path

# Must be set before career_compass.config is imported: fast, deterministic tests
# that never try to load an embedding model.
os.environ["CAREER_COMPASS_DISABLE_EMBEDDINGS"] = "1"

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pytest  # noqa: E402

from career_compass.config import SYNTHETIC_JDS_DIR, SYNTHETIC_RESUMES_DIR  # noqa: E402
from career_compass.semantic import TfidfBackend  # noqa: E402
from career_compass.taxonomy import load_taxonomy  # noqa: E402

REF_DATE = date(2026, 11, 1)

SAMPLE_RESUME = """Jane Example
Springfield | jane.example@example.com | +1 555 0100 123 | linkedin.com/in/jane-example

PROFESSIONAL SUMMARY
Data analyst with 3 years of experience turning data into decisions.

WORK EXPERIENCE
Data Analyst | Example Corp | Jan 2024 - Present
- Built Power BI dashboards and wrote SQL queries against Postgres for the finance team.
- Ran A/B tests and presented findings to stakeholders.
Junior Analyst | Sample Ltd | Mar 2022 - Dec 2023
- Cleaned data with pandas and automated reports in Excel.

EDUCATION
B.Sc. in Economics, Example University, 2021

SKILLS
Python, SQL, Tableau, Excel

CERTIFICATIONS
Microsoft Certified: Power BI Data Analyst Associate
"""

SAMPLE_JD = """Senior Data Analyst
Example Co - Remote

About us
We are a company that uses Kubernetes everywhere.

Responsibilities
- Build dashboards and reports for business stakeholders

Requirements
- 4+ years of experience in analytics
- Bachelor's degree in Statistics, Economics or a related field
- Strong SQL and Power BI skills
- Experience with Python

Nice to have
- Experience with dbt
- Familiarity with Looker
"""


@pytest.fixture(scope="session")
def taxonomy():
    return load_taxonomy()


@pytest.fixture(scope="session")
def tfidf():
    return TfidfBackend()


@pytest.fixture
def resume_dir():
    return SYNTHETIC_RESUMES_DIR


@pytest.fixture
def jd_dir():
    return SYNTHETIC_JDS_DIR


@pytest.fixture
def db(tmp_path):
    return tmp_path / "test.db"
