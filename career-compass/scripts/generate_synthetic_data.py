"""Generate the SYNTHETIC demonstration dataset for Career Compass.

Everything produced by this script is fictional: people, companies, universities,
job descriptions, job postings and market trends. Outputs (all under
data/synthetic/):

* resumes/            14 synthetic resumes (.txt; three are also rendered to .pdf/.docx)
* job_descriptions/   16 synthetic job descriptions (.txt), 2 per role
* job_postings.csv    ~1,400 dated synthetic job postings (2023-01 .. 2026-10)
* ground_truth.json   labels used by scripts/evaluate.py (skills written into each
                      document, years of experience, education level, target role)

The script is deterministic (fixed seed and fixed reference date), so re-running
it reproduces identical files.

Usage:
    python scripts/generate_synthetic_data.py
"""
from __future__ import annotations

import csv
import json
import random
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from career_compass.config import (  # noqa: E402
    SYNTHETIC_DIR,
    SYNTHETIC_GROUND_TRUTH,
    SYNTHETIC_JDS_DIR,
    SYNTHETIC_POSTINGS_CSV,
    SYNTHETIC_RESUMES_DIR,
)
from career_compass.taxonomy import load_taxonomy  # noqa: E402

SEED = 42
REFERENCE_DATE = date(2026, 11, 1)   # "today" for all generated documents
POSTINGS_START = (2023, 1)
POSTINGS_END = (2026, 10)

# --------------------------------------------------------------------------- #
# Role definitions
# --------------------------------------------------------------------------- #
ROLES: dict[str, dict] = {
    "data_scientist": {
        "title": "Data Scientist",
        "core": ["Python", "SQL", "Machine Learning", "Statistics", "Pandas", "scikit-learn", "Feature Engineering",
                 "Model Evaluation", "Hypothesis Testing", "Data Visualization", "Communication"],
        "preferred": ["XGBoost", "Deep Learning", "PyTorch", "A/B Testing", "AWS", "Docker", "Apache Spark",
                      "Time Series Analysis", "Explainable AI", "Git"],
        "edu": 2, "fields": ["Computer Science", "Statistics", "Mathematics", "Data Science"],
        "domain": "data science",
        "resp": ["Build and validate predictive models that support product and business decisions",
                 "Design experiments and analyse their results with appropriate rigour",
                 "Translate business questions into well-defined analytical problems",
                 "Present findings to technical and non-technical audiences",
                 "Monitor the performance of models after release"],
    },
    "data_analyst": {
        "title": "Data Analyst",
        "core": ["SQL", "Excel", "Power BI", "Data Analysis", "Data Visualization", "Statistics", "Dashboards",
                 "Communication", "Data Cleaning", "Stakeholder Management"],
        "preferred": ["Python", "Tableau", "A/B Testing", "Pandas", "DAX", "Looker", "BigQuery"],
        "edu": 2, "fields": ["Statistics", "Economics", "Business Analytics", "Mathematics"],
        "domain": "data analysis",
        "resp": ["Answer recurring and ad-hoc business questions with data",
                 "Own a set of KPI reports used by regional managers",
                 "Investigate unexpected changes in key metrics",
                 "Document metric definitions and data sources"],
    },
    "ml_engineer": {
        "title": "Machine Learning Engineer",
        "core": ["Python", "Machine Learning", "PyTorch", "Docker", "Model Deployment", "REST APIs", "Git", "SQL",
                 "MLOps", "Unit Testing"],
        "preferred": ["Kubernetes", "AWS", "MLflow", "TensorFlow", "CI/CD", "FastAPI", "Apache Spark",
                      "Model Monitoring"],
        "edu": 2, "fields": ["Computer Science", "Software Engineering", "Artificial Intelligence"],
        "domain": "machine learning engineering",
        "resp": ["Take models from prototype to reliable production services",
                 "Build training and inference pipelines with automated tests",
                 "Work with data scientists to improve model quality and latency",
                 "Own the monitoring and on-call rotation for ML services"],
    },
    "data_engineer": {
        "title": "Data Engineer",
        "core": ["Python", "SQL", "ETL", "Apache Spark", "Airflow", "Data Modeling", "Data Warehousing", "AWS", "Git"],
        "preferred": ["Apache Kafka", "dbt", "Snowflake", "Databricks", "Docker", "Terraform", "Scala",
                      "Data Quality", "CI/CD"],
        "edu": 2, "fields": ["Computer Science", "Information Technology", "Software Engineering"],
        "domain": "data engineering",
        "resp": ["Design, build and operate batch and incremental pipelines",
                 "Model data for analytics and machine-learning use cases",
                 "Improve reliability, cost and observability of the data platform",
                 "Partner with analysts and scientists on data needs"],
    },
    "nlp_engineer": {
        "title": "NLP Engineer",
        "core": ["Python", "NLP", "PyTorch", "Hugging Face", "Transformer Models", "Machine Learning",
                 "Large Language Models", "Embeddings", "Text Classification"],
        "preferred": ["Retrieval-Augmented Generation", "LangChain", "Vector Databases", "spaCy",
                      "Named Entity Recognition", "Docker", "LLM Fine-tuning", "AWS"],
        "edu": 3, "fields": ["Computer Science", "Computational Linguistics", "Artificial Intelligence"],
        "domain": "natural language processing",
        "resp": ["Build language-understanding features for our document products",
                 "Evaluate and adapt pretrained language models for our domain",
                 "Create evaluation datasets and quality metrics for text models",
                 "Ship models to production together with the platform team"],
    },
    "bi_developer": {
        "title": "BI Developer",
        "core": ["SQL", "Power BI", "DAX", "Data Modeling", "Dashboards", "Data Warehousing", "Excel",
                 "Stakeholder Management"],
        "preferred": ["Tableau", "SQL Server", "Azure", "ETL", "Python", "Data Storytelling"],
        "edu": 2, "fields": ["Information Systems", "Business Analytics", "Computer Science"],
        "domain": "business intelligence",
        "resp": ["Develop and maintain the company's reporting layer",
                 "Gather reporting requirements from finance and operations",
                 "Optimise report performance and refresh schedules",
                 "Train business users on self-service reporting"],
    },
    "mlops_engineer": {
        "title": "MLOps Engineer",
        "core": ["Python", "Docker", "Kubernetes", "CI/CD", "MLOps", "AWS", "Terraform", "Linux",
                 "Model Monitoring", "Git"],
        "preferred": ["MLflow", "Kubeflow", "Prometheus", "Grafana", "GitHub Actions", "Airflow", "Bash"],
        "edu": 2, "fields": ["Computer Science", "Software Engineering", "Information Technology"],
        "domain": "ML platform engineering",
        "resp": ["Build and run the platform our ML teams use to train and serve models",
                 "Automate infrastructure and release processes",
                 "Define standards for model packaging, versioning and rollback",
                 "Improve observability of production models"],
    },
    "backend_developer": {
        "title": "Backend Developer (Python)",
        "core": ["Python", "REST APIs", "FastAPI", "PostgreSQL", "Docker", "Git", "Unit Testing",
                 "Object-Oriented Programming", "System Design"],
        "preferred": ["Django", "Redis", "Kubernetes", "AWS", "CI/CD", "Microservices", "GraphQL", "Linux"],
        "edu": 2, "fields": ["Computer Science", "Software Engineering", "Computer Engineering"],
        "domain": "backend development",
        "resp": ["Design and build services behind our customer-facing applications",
                 "Write well-tested, maintainable code and review that of others",
                 "Improve performance and reliability of existing services",
                 "Contribute to technical design discussions"],
    },
}

# Surface forms used when writing a skill into a document (tests alias handling).
SURFACE_FORMS = {
    "scikit-learn": ["scikit-learn", "sklearn"],
    "PostgreSQL": ["PostgreSQL", "Postgres"],
    "Kubernetes": ["Kubernetes", "k8s"],
    "Machine Learning": ["machine learning", "Machine Learning"],
    "Apache Spark": ["Apache Spark", "Spark"],
    "Apache Kafka": ["Apache Kafka", "Kafka"],
    "Data Visualization": ["data visualization", "data visualisation"],
    "Statistics": ["statistics", "statistical analysis"],
    "Hypothesis Testing": ["hypothesis testing"],
    "Model Evaluation": ["model evaluation", "cross-validation"],
    "Feature Engineering": ["feature engineering"],
    "Data Cleaning": ["data cleaning", "data wrangling"],
    "Data Analysis": ["data analysis"],
    "Time Series Analysis": ["time series analysis", "time-series forecasting"],
    "Explainable AI": ["SHAP", "model explainability"],
    "Deep Learning": ["deep learning", "neural networks"],
    "Model Deployment": ["model deployment", "model serving"],
    "REST APIs": ["REST APIs", "RESTful services"],
    "Unit Testing": ["unit testing", "pytest"],
    "MLOps": ["MLOps"],
    "Model Monitoring": ["model monitoring"],
    "ETL": ["ETL pipelines", "ETL"],
    "Data Modeling": ["data modeling", "dimensional modelling"],
    "Data Warehousing": ["data warehousing"],
    "Data Quality": ["data quality checks"],
    "NLP": ["NLP", "natural language processing"],
    "Transformer Models": ["transformer models", "BERT"],
    "Large Language Models": ["large language models", "LLMs"],
    "Embeddings": ["sentence embeddings", "text embeddings"],
    "Text Classification": ["text classification"],
    "Retrieval-Augmented Generation": ["retrieval-augmented generation (RAG)", "RAG"],
    "Vector Databases": ["vector databases", "FAISS"],
    "Named Entity Recognition": ["named entity recognition"],
    "LLM Fine-tuning": ["fine-tuning", "LoRA"],
    "Dashboards": ["dashboards", "KPI dashboards"],
    "Data Storytelling": ["data storytelling"],
    "Object-Oriented Programming": ["object-oriented programming", "OOP"],
    "System Design": ["system design"],
    "Microservices": ["microservices"],
    "CI/CD": ["CI/CD"],
    "A/B Testing": ["A/B testing"],
    "Excel": ["Excel", "Microsoft Excel"],
    "Power BI": ["Power BI"],
}

# Phrases for skills that read badly as "experience with X".
JD_PHRASES = {
    "Communication": "Excellent communication skills",
    "Stakeholder Management": "Experience working with business stakeholders",
    "Data Storytelling": "Ability to turn analysis into clear data storytelling",
    "Statistics": "Solid grounding in statistics",
    "Object-Oriented Programming": "Good understanding of object-oriented programming",
    "System Design": "Ability to reason about system design trade-offs",
}

FIRST = ["Aarav", "Maya", "Jonas", "Priya", "Tomasz", "Leila", "Daniel", "Ananya", "Kofi", "Elena", "Rohan",
         "Sofia", "Hiro", "Amara", "Lucas", "Ishita"]
LAST = ["Verma", "Okafor", "Lindqvist", "Raman", "Novak", "Haddad", "Moreau", "Iyer", "Mensah", "Petrova",
        "Kulkarni", "Alvarez", "Tanaka", "Nwosu", "Fischer", "Sharma"]
CITIES = ["Bengaluru, India", "Hyderabad, India", "Pune, India", "Chennai, India", "London, UK", "Berlin, Germany",
          "Toronto, Canada", "Singapore", "Dublin, Ireland", "Remote"]
COMPANIES = ["Aldercrest Labs", "Kestrel Logistics", "Bluefen Health", "Quillon Finance", "Marrowgate Retail",
             "Tidewell Energy", "Orrin Telecom", "Saltmarsh Insurance", "Fernhollow Media", "Brightkiln Software",
             "Cobaltway Analytics", "Pinemark Travel"]
UNIVERSITIES = ["Westbrook Institute of Technology", "University of Larchmont", "Rivergate University",
                "Eastvale College of Engineering", "Northmere University"]
DOMAINS = ["retail", "logistics", "healthcare", "fintech", "insurance", "e-commerce", "energy", "telecom"]
OBJECTIVES = [
    "improve the accuracy of monthly {d} planning figures",
    "automate a recurring {d} reporting task",
    "support a {d} pricing review",
    "shorten turnaround time for ad-hoc requests from the {d} team",
    "deliver a {d} customer-segmentation study",
    "replace a fragile spreadsheet process in the {d} business",
    "make an internal {d} tool faster and easier to maintain",
]
BULLET_2 = ["Applied {a} and {b} to {o}.", "Used {a} together with {b} to {o}.", "Combined {a} with {b} to {o}."]
BULLET_1 = ["Applied {a} to {o}.", "Worked hands-on with {a} to {o}.", "Introduced {a} into the team workflow to {o}."]
DEGREES = {
    1: ["Diploma"],
    2: ["B.Sc.", "Bachelor of Technology", "B.E."],
    3: ["M.Sc.", "Master of Science"],
    4: ["PhD"],
}
LEVEL_TITLES = {"fresher": "Intern", "junior": "Junior", "mid": "", "senior": "Senior"}

# --------------------------------------------------------------------------- #
# Resume personas
# --------------------------------------------------------------------------- #
PERSONAS = [
    # id, role, level, core fraction, preferred fraction, substitutions, extra role, education level
    ("R01", "data_scientist", "mid", 0.95, 0.5, {}, None, 3),
    ("R02", "data_scientist", "junior", 0.55, 0.2, {}, None, 2),
    ("R03", "data_analyst", "mid", 0.95, 0.5, {}, None, 2),
    ("R04", "data_analyst", "mid", 0.9, 0.3, {}, "data_scientist", 2),     # analyst moving to DS
    ("R05", "ml_engineer", "senior", 0.95, 0.6, {}, None, 3),
    ("R06", "data_engineer", "mid", 0.95, 0.5, {}, None, 2),
    ("R07", "backend_developer", "mid", 0.9, 0.4, {}, "data_engineer", 2),  # backend moving to DE
    ("R08", "nlp_engineer", "mid", 0.95, 0.5, {}, None, 3),
    ("R09", "bi_developer", "senior", 0.95, 0.5, {}, None, 2),
    ("R10", "mlops_engineer", "mid", 0.95, 0.5, {}, None, 2),
    ("R11", "backend_developer", "senior", 0.95, 0.5, {}, None, 2),
    ("R12", "data_scientist", "fresher", 0.5, 0.1, {}, None, 2),
    ("R13", "data_scientist", "senior", 0.9, 0.4, {"PyTorch": "TensorFlow"}, None, 3),
    ("R14", "data_analyst", "junior", 0.8, 0.3, {"Power BI": "Tableau", "DAX": None}, None, 2),
]
LEVEL_MONTHS = {"fresher": [6], "junior": [12, 10], "mid": [26, 22], "senior": [34, 30, 24]}

# --------------------------------------------------------------------------- #
# Market trend assumptions for synthetic postings (probability at start -> end)
# These are ASSUMPTIONS baked into the synthetic data, not real market facts.
# --------------------------------------------------------------------------- #
TRENDS = {
    "Large Language Models": {"data_scientist": (0.05, 0.45), "ml_engineer": (0.05, 0.5), "nlp_engineer": (0.4, 0.9),
                              "data_analyst": (0.0, 0.1)},
    "Retrieval-Augmented Generation": {"nlp_engineer": (0.05, 0.7), "ml_engineer": (0.0, 0.3),
                                       "data_scientist": (0.0, 0.2)},
    "LangChain": {"nlp_engineer": (0.0, 0.4), "ml_engineer": (0.0, 0.2)},
    "Vector Databases": {"nlp_engineer": (0.05, 0.5), "ml_engineer": (0.0, 0.25), "backend_developer": (0.0, 0.15)},
    "Hadoop": {"data_engineer": (0.4, 0.08), "data_scientist": (0.1, 0.02)},
    "TensorFlow": {"ml_engineer": (0.55, 0.3), "data_scientist": (0.3, 0.15), "nlp_engineer": (0.4, 0.15)},
    "PyTorch": {"ml_engineer": (0.5, 0.75), "data_scientist": (0.25, 0.4), "nlp_engineer": (0.6, 0.85)},
    "dbt": {"data_engineer": (0.1, 0.5), "data_analyst": (0.02, 0.15), "bi_developer": (0.02, 0.15)},
    "Databricks": {"data_engineer": (0.15, 0.45), "data_scientist": (0.05, 0.15)},
    "Snowflake": {"data_engineer": (0.2, 0.4), "bi_developer": (0.1, 0.2)},
    "Power BI": {"data_analyst": (0.45, 0.6), "bi_developer": (0.7, 0.8)},
    "Tableau": {"data_analyst": (0.45, 0.3), "bi_developer": (0.4, 0.25)},
}
ROLE_WEIGHTS = {  # (start, end) share of postings
    "data_scientist": (0.18, 0.16), "data_analyst": (0.20, 0.18), "ml_engineer": (0.12, 0.15),
    "data_engineer": (0.15, 0.15), "nlp_engineer": (0.04, 0.10), "bi_developer": (0.10, 0.08),
    "mlops_engineer": (0.06, 0.08), "backend_developer": (0.15, 0.10),
}


def surface(skill: str, rng: random.Random) -> str:
    return rng.choice(SURFACE_FORMS.get(skill, [skill]))


def months_back(ref: date, months: int) -> tuple[int, int]:
    idx = ref.year * 12 + (ref.month - 1) - months
    return idx // 12, idx % 12 + 1


def fmt_month(ym: tuple[int, int]) -> str:
    return date(ym[0], ym[1], 1).strftime("%b %Y")


# --------------------------------------------------------------------------- #
# Job descriptions
# --------------------------------------------------------------------------- #
def jd_requirement_lines(skills: list[str], rng: random.Random) -> list[str]:
    lines, pending = [], []
    for s in skills:
        if s in JD_PHRASES:
            lines.append(JD_PHRASES[s])
        else:
            pending.append(s)
    templates_1 = ["Hands-on experience with {a}", "Proficiency in {a}", "Practical experience using {a}"]
    templates_2 = ["Experience with {a} and {b}", "Working knowledge of {a} and {b}"]
    while pending:
        if len(pending) >= 2 and rng.random() < 0.5:
            a, b = pending.pop(0), pending.pop(0)
            lines.append(rng.choice(templates_2).format(a=surface(a, rng), b=surface(b, rng)))
        else:
            a = pending.pop(0)
            lines.append(rng.choice(templates_1).format(a=surface(a, rng)))
    rng.shuffle(lines)
    return lines


def make_jd(role_key: str, seniority: str, idx: int, rng: random.Random) -> tuple[str, dict]:
    role = ROLES[role_key]
    years = rng.choice([2, 3, 4]) if seniority == "mid" else rng.choice([5, 6, 7])
    n_req = rng.randint(7, min(9, len(role["core"])))
    required = role["core"][:3] + rng.sample(role["core"][3:], n_req - 3)
    preferred = rng.sample(role["preferred"], rng.randint(3, 5))
    edu = role["edu"]
    title = ("Senior " if seniority == "senior" else "") + role["title"]
    company = rng.choice(COMPANIES)
    fields = rng.sample(role["fields"], 2)
    degree = {2: "Bachelor's degree", 3: "Master's degree"}[edu]
    lines = [
        title,
        f"{company} - {rng.choice(CITIES)}",
        "",
        "About us",
        f"{company} is a fictional organisation used in synthetic demonstration data. "
        f"We work in the {rng.choice(DOMAINS)} sector.",
        "",
        "What you'll do",
        *[f"- {r}" for r in rng.sample(role["resp"], min(4, len(role["resp"])))],
        "",
        "Requirements",
        f"- {years}+ years of professional experience in {role['domain']}",
        f"- {degree} in {fields[0]}, {fields[1]} or a related field",
        *[f"- {ln}" for ln in jd_requirement_lines(required, rng)],
        "",
        "Nice to have",
        *[f"- {ln}" for ln in jd_requirement_lines(preferred, rng)],
        "",
        "What we offer",
        "- Flexible working, learning budget and a supportive team",
    ]
    truth = {"role": role_key, "seniority": seniority, "title": title, "required": sorted(required),
             "preferred": sorted(preferred), "min_years": years, "education_level": edu}
    return "\n".join(lines) + "\n", truth


# --------------------------------------------------------------------------- #
# Resumes
# --------------------------------------------------------------------------- #
def make_resume(persona: tuple, name: str, rng: random.Random) -> tuple[str, dict]:
    pid, role_key, level, core_frac, pref_frac, subs, extra_role, edu_level = persona
    role = ROLES[role_key]
    core = role["core"][:]
    n_core = max(3, round(len(core) * core_frac))
    skills = core[:2] + rng.sample(core[2:], n_core - 2)
    skills += rng.sample(role["preferred"], round(len(role["preferred"]) * pref_frac))
    if extra_role:
        skills += rng.sample(ROLES[extra_role]["core"], 4)
    # substitutions (e.g. TensorFlow instead of PyTorch); None removes the skill
    out_skills = []
    for s in skills:
        s2 = subs.get(s, s) if s in subs else s
        if s2 and s2 not in out_skills:
            out_skills.append(s2)
    skills = out_skills

    # Jobs, most recent first
    durations = LEVEL_MONTHS[level]
    jobs = []
    end_offset = 0
    for i, dur in enumerate(durations):
        start = months_back(REFERENCE_DATE, end_offset + dur)
        end = months_back(REFERENCE_DATE, end_offset)
        jobs.append((start, None if i == 0 else end))
        end_offset += dur + rng.choice([0, 1, 2])
    total_months = sum(durations)

    # distribute skills across jobs and projects
    shuffled = skills[:]
    rng.shuffle(shuffled)
    per_job = [shuffled[i::len(jobs) + 1] for i in range(len(jobs) + 1)]   # last bucket -> projects
    first, last = name.split()
    email = f"{first.lower()}.{last.lower()}@example.com"
    phone = f"+1 555 01{rng.randint(10, 99)} {rng.randint(100, 999)}"
    city = rng.choice(CITIES[:-1])
    domain = rng.choice(DOMAINS)
    lines = [name, f"{city} | {email} | {phone}", "", "SUMMARY"]
    years = round(total_months / 12, 1)
    if level == "fresher":
        lines.append(f"Recent graduate looking for an entry-level {role['title']} position.")
    else:
        lines.append(f"{role['title']} with {years:g} years of experience in the {domain} sector.")
    lines += ["", "EXPERIENCE"]
    for (start, end), job_skills in zip(jobs, per_job):
        title = (LEVEL_TITLES[level] + " " + role["title"]).strip()
        company = rng.choice(COMPANIES)
        lines.append(f"{title} | {company} | {fmt_month(start)} - {fmt_month(end) if end else 'Present'}")
        sk = job_skills[:]
        while sk:
            o = rng.choice(OBJECTIVES).format(d=rng.choice(DOMAINS))
            if len(sk) >= 2:
                a, b = sk.pop(), sk.pop()
                lines.append("- " + rng.choice(BULLET_2).format(a=surface(a, rng), b=surface(b, rng), o=o))
            else:
                a = sk.pop()
                lines.append("- " + rng.choice(BULLET_1).format(a=surface(a, rng), o=o))
        lines.append("")
    lines.append("PROJECTS")
    proj = per_job[-1] or skills[:2]
    lines.append(f"{domain.title()} insights prototype")
    lines.append("- Built using " + ", ".join(surface(s, rng) for s in proj) + ".")
    lines += ["", "EDUCATION"]
    field = rng.choice(role["fields"])
    grad_year = REFERENCE_DATE.year - (total_months // 12) - (0 if level == "fresher" else 1)
    degree = rng.choice(DEGREES[edu_level])
    lines.append(f"{degree} in {field}, {rng.choice(UNIVERSITIES)}, {grad_year}")
    if edu_level >= 3:
        lines.append(f"{rng.choice(DEGREES[2])} in {rng.choice(role['fields'][:1])}, {rng.choice(UNIVERSITIES)}, "
                     f"{grad_year - 2}")
    lines += ["", "SKILLS"]
    # Plain group labels (taxonomy category names such as "DevOps & MLOps" would
    # themselves be detected as skills, which real resumes rarely do).
    tax = load_taxonomy()
    tool_cats = {"Cloud Platforms", "DevOps & MLOps", "Visualization & BI", "Software Engineering",
                 "Databases & SQL", "Data Engineering"}
    technical = [surface(s, rng) for s in skills if tax.category_of(s) not in tool_cats]
    tools = [surface(s, rng) for s in skills if tax.category_of(s) in tool_cats]
    if technical:
        lines.append("Technical: " + ", ".join(technical))
    if tools:
        lines.append("Tools and platforms: " + ", ".join(tools))
    if "AWS" in skills and rng.random() < 0.7:
        lines += ["", "CERTIFICATIONS", "AWS Certified Cloud Practitioner"]
    truth = {"id": pid, "target_role": role_key, "level": level, "skills": sorted(skills), "years": years,
             "education_level": edu_level, "fit": "career-switcher" if extra_role else
             ("partial" if core_frac < 0.8 or subs else "strong")}
    return "\n".join(lines) + "\n", truth


def render_pdf(text: str, path: Path) -> None:
    from fpdf import FPDF
    from fpdf.enums import XPos, YPos

    pdf = FPDF(format="A4")
    pdf.add_page()
    pdf.set_margins(18, 18, 18)
    for i, line in enumerate(text.split("\n")):
        if i == 0:
            pdf.set_font("Helvetica", "B", 15)
        elif line.isupper() and line.strip():
            pdf.set_font("Helvetica", "B", 11)
        else:
            pdf.set_font("Helvetica", "", 9.5)
        pdf.multi_cell(0, 5, line.replace("•", "-") or " ", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.output(str(path))


def render_docx(text: str, path: Path) -> None:
    import docx

    document = docx.Document()
    lines = text.split("\n")
    document.add_heading(lines[0], level=1)
    for line in lines[1:]:
        if line.isupper() and line.strip():
            document.add_heading(line.title(), level=2)
        elif line.startswith("- "):
            document.add_paragraph(line[2:], style="List Bullet")
        elif line.strip():
            document.add_paragraph(line)
    document.save(str(path))


# --------------------------------------------------------------------------- #
# Job postings for market trends
# --------------------------------------------------------------------------- #
def make_postings(rng: random.Random) -> list[dict]:
    rows = []
    months = []
    y, m = POSTINGS_START
    while (y, m) <= POSTINGS_END:
        months.append((y, m))
        m += 1
        if m > 12:
            y, m = y + 1, 1
    n_months = len(months)
    pid = 0
    for mi, (y, m) in enumerate(months):
        t = mi / (n_months - 1)
        weights = {r: a + (b - a) * t for r, (a, b) in ROLE_WEIGHTS.items()}
        for _ in range(rng.randint(24, 36)):
            role_key = rng.choices(list(weights), weights=list(weights.values()))[0]
            role = ROLES[role_key]
            skills = []
            for s in role["core"]:
                if s in TRENDS and role_key in TRENDS[s]:
                    continue
                if rng.random() < 0.72:
                    skills.append(s)
            for s in role["preferred"]:
                if s in TRENDS and role_key in TRENDS[s]:
                    continue
                if rng.random() < 0.3:
                    skills.append(s)
            for s, per_role in TRENDS.items():
                if role_key in per_role:
                    a, b = per_role[role_key]
                    if rng.random() < a + (b - a) * t:
                        skills.append(s)
            seniority = rng.choices(["Junior", "Mid", "Senior"], weights=[0.25, 0.45, 0.30])[0]
            years = {"Junior": rng.choice([0, 1, 2]), "Mid": rng.choice([2, 3, 4]), "Senior": rng.choice([5, 6, 7, 8])}[seniority]
            title = (seniority + " " if seniority != "Mid" else "") + role["title"]
            rng.shuffle(skills)
            req = skills[: max(1, int(len(skills) * 0.7))]
            pref = skills[len(req):]
            desc = [title, "Requirements:"]
            if years:
                desc.append(f"- {years}+ years of experience in {role['domain']}")
            desc += [f"- {ln}" for ln in jd_requirement_lines(req, rng)]
            if pref:
                desc.append("Nice to have:")
                desc += [f"- {ln}" for ln in jd_requirement_lines(pref, rng)]
            pid += 1
            rows.append({
                "posting_id": f"P{pid:05d}",
                "posted_date": date(y, m, rng.randint(1, 28)).isoformat(),
                "role": role["title"],
                "seniority": seniority,
                "location": rng.choice(CITIES),
                "company": rng.choice(COMPANIES),
                "title": title,
                "min_years": years,
                "description": "\n".join(desc),
                "generated_skills": ";".join(sorted(skills)),
            })
    return rows


def main() -> None:
    rng = random.Random(SEED)
    for d in (SYNTHETIC_RESUMES_DIR, SYNTHETIC_JDS_DIR):
        d.mkdir(parents=True, exist_ok=True)
        for old in d.iterdir():
            if old.is_file():
                old.unlink()

    truth = {"_note": "SYNTHETIC ground truth generated by scripts/generate_synthetic_data.py",
             "seed": SEED, "reference_date": REFERENCE_DATE.isoformat(), "resumes": {}, "job_descriptions": {}}

    # Job descriptions: 2 per role
    n = 0
    for role_key in ROLES:
        for seniority in ("mid", "senior"):
            n += 1
            text, t = make_jd(role_key, seniority, n, rng)
            fname = f"JD{n:02d}_{role_key}_{seniority}.txt"
            (SYNTHETIC_JDS_DIR / fname).write_text(text, encoding="utf-8")
            truth["job_descriptions"][fname] = t

    # Resumes
    names = set()
    for persona in PERSONAS:
        while True:
            name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
            if name not in names:
                names.add(name)
                break
        text, t = make_resume(persona, name, rng)
        fname = f"{persona[0]}_{persona[1]}_{persona[2]}.txt"
        (SYNTHETIC_RESUMES_DIR / fname).write_text(text, encoding="utf-8")
        t["name"] = name
        truth["resumes"][fname] = t
        if persona[0] in ("R01", "R06"):
            render_pdf(text, SYNTHETIC_RESUMES_DIR / fname.replace(".txt", ".pdf"))
        if persona[0] in ("R01", "R03"):
            render_docx(text, SYNTHETIC_RESUMES_DIR / fname.replace(".txt", ".docx"))

    # Postings
    rows = make_postings(rng)
    with open(SYNTHETIC_POSTINGS_CSV, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    SYNTHETIC_GROUND_TRUTH.write_text(json.dumps(truth, indent=2), encoding="utf-8")
    print(f"Wrote {len(truth['resumes'])} resumes, {len(truth['job_descriptions'])} job descriptions and "
          f"{len(rows)} postings to {SYNTHETIC_DIR}")


if __name__ == "__main__":
    main()
