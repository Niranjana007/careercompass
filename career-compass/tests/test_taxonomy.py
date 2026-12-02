import json

import pytest

from career_compass.config import LEARNING_PATHS_PATH
from career_compass.taxonomy import SkillTaxonomy


def found(tax, text):
    return set(tax.find(text))


@pytest.mark.parametrize("text,skill", [
    ("Built models with sklearn", "scikit-learn"),
    ("Stored data in Postgres", "PostgreSQL"),
    ("Deployed on k8s", "Kubernetes"),
    ("Strong in Natural Language Processing", "NLP"),
    ("Used scikit learn daily", "scikit-learn"),
    ("Machine-learning pipelines", "Machine Learning"),
    ("Experience with C++ and C#", "C++"),
    ("Experience with C++ and C#", "C#"),
    ("Node.js services", "Node.js"),
    ("ASP.NET Core APIs", ".NET"),
    ("CI/CD with GitHub Actions", "CI/CD"),
])
def test_aliases(taxonomy, text, skill):
    assert skill in found(taxonomy, text)


@pytest.mark.parametrize("text,absent", [
    ("JavaScript developer", "Java"),
    ("PostgreSQL and MySQL", "SQL"),          # SQL only via 'implies', not a direct hit
    ("We excel at teamwork", "Excel"),
    ("Worked in R&D on new products", "R"),
    ("Let's go to the office", "Go"),
    ("He boosted sales significantly", "Gradient Boosting"),
    ("Text classification with BERT", "Supervised Learning"),  # nested inside a longer skill
    ("Pipelines on GitHub Actions", "Git"),                     # nested inside a longer skill
    ("Bert Jansen, team lead", "Transformer Models"),          # short acronyms are case-sensitive
])
def test_false_positive_guards(taxonomy, text, absent):
    assert absent not in found(taxonomy, text)


@pytest.mark.parametrize("text", ["Python, R and SQL", "Languages: R, Python", "Python/R"])
def test_r_language_detected_in_lists(taxonomy, text):
    assert "R" in found(taxonomy, text)


def test_evidence_and_counts(taxonomy):
    m = taxonomy.find("Line one uses Python.\nLine two also uses Python and Docker.")
    assert m["Python"].count == 2
    assert m["Python"].evidence[0] == "Line one uses Python."
    assert m["Docker"].evidence == ["Line two also uses Python and Docker."]


def test_implied_closure_is_transitive(taxonomy):
    implied = taxonomy.implied_closure({"PySpark"})
    assert implied["Apache Spark"] == "PySpark"
    assert implied["Python"] == "PySpark"
    implied = taxonomy.implied_closure({"Prompt Engineering"})
    assert "Large Language Models" in implied and "NLP" in implied


def test_substitutes_and_groups(taxonomy):
    assert "TensorFlow" in taxonomy.substitutes("PyTorch")
    assert "PyTorch" not in taxonomy.substitutes("PyTorch")
    assert taxonomy.shared_group_label("Tableau", "Power BI") == "Business intelligence tools"
    assert taxonomy.substitutes("Unknown skill") == set()


def test_resolve(taxonomy):
    assert taxonomy.resolve("sklearn") == "scikit-learn"
    assert taxonomy.resolve("  POSTGRES ") == "PostgreSQL"
    assert taxonomy.resolve("Salesforce") is None


def test_taxonomy_validation_rejects_bad_references():
    data = {"categories": [{"name": "X"}], "groups": {}, "skills": [
        {"name": "A", "category": "X", "implies": ["Missing"]}]}
    with pytest.raises(ValueError, match="unknown skill"):
        SkillTaxonomy(data)


def test_learning_paths_reference_known_skills_and_categories(taxonomy):
    paths = json.loads(LEARNING_PATHS_PATH.read_text(encoding="utf-8"))
    unknown = [s for s in paths["skills"] if s not in taxonomy.skills]
    assert not unknown, f"learning_paths.json references unknown skills: {unknown}"
    for cat in taxonomy.categories:
        assert cat in paths["category_defaults"], f"missing category default for {cat}"
    for entry in paths["skills"].values():
        for r in entry.get("resources", []):
            assert r["title"]
            assert r.get("url", "https://").startswith("https://")
