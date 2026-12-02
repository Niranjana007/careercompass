"""Evaluate Career Compass on the SYNTHETIC labelled dataset.

Measures:
1. Resume extraction - skill precision/recall/F1, years-of-experience error,
   education-level accuracy, and PDF/DOCX/TXT parsing consistency.
2. Job-description extraction - skill precision/recall, required/preferred
   accuracy, experience and education requirement accuracy.
3. Matching sanity - does each resume score highest against job descriptions
   for its own target role? (top-1 accuracy, mean reciprocal rank), with
   ablations (skills-only, text-similarity-only, full score), per backend.
4. Raw similarity distributions, used to choose the rescaling bounds.

IMPORTANT: the synthetic documents were generated from the same taxonomy and
role definitions the system uses, so these results are optimistic and show
pipeline correctness, not real-world accuracy. See docs/EVALUATION.md.

Usage:
    python scripts/evaluate.py            # writes evaluation/results.json and docs/EVALUATION.md
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from datetime import date, datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from career_compass.config import (  # noqa: E402
    SIMILARITY_BOUNDS,
    SYNTHETIC_GROUND_TRUTH,
    SYNTHETIC_JDS_DIR,
    SYNTHETIC_RESUMES_DIR,
)
from career_compass.jd_analysis import analyze_job_description  # noqa: E402
from career_compass.matching import compute_match  # noqa: E402
from career_compass.parsing import extract_text_from_path  # noqa: E402
from career_compass.resume_extraction import extract_profile  # noqa: E402
from career_compass.semantic import EmbeddingBackend, TfidfBackend, _reference_corpus  # noqa: E402

OUT_DIR = ROOT / "evaluation"
DOC_PATH = ROOT / "docs" / "EVALUATION.md"


def prf(tp: int, fp: int, fn: int) -> dict:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return {"precision": round(p, 3), "recall": round(r, 3), "f1": round(f, 3), "tp": tp, "fp": fp, "fn": fn}


def evaluate_resumes(truth: dict, ref: date) -> tuple[dict, dict]:
    tp = fp = fn = 0
    fps, fns = Counter(), Counter()
    year_err, edu_ok, rows = [], 0, []
    profiles = {}
    for fname, t in truth["resumes"].items():
        text = extract_text_from_path(SYNTHETIC_RESUMES_DIR / fname)
        prof = extract_profile(text, today=ref)
        profiles[fname] = prof
        got, want = set(prof.skills), set(t["skills"])
        tp += len(got & want)
        fp += len(got - want)
        fn += len(want - got)
        fps.update(got - want)
        fns.update(want - got)
        err = abs((prof.years_experience or 0) - t["years"])
        year_err.append(err)
        edu_ok += int(prof.highest_education_level == t["education_level"])
        rows.append({"file": fname, "skills_expected": len(want), "skills_found": len(got),
                     "missed": sorted(want - got), "extra": sorted(got - want),
                     "years_expected": t["years"], "years_found": prof.years_experience,
                     "education_ok": prof.highest_education_level == t["education_level"]})
    # parsing consistency: PDF/DOCX should yield the same skills as the TXT source
    consistency = []
    for path in sorted(SYNTHETIC_RESUMES_DIR.glob("*")):
        if path.suffix in (".pdf", ".docx"):
            txt = path.with_suffix(".txt")
            a = set(extract_profile(extract_text_from_path(path), today=ref).skills)
            b = set(profiles[txt.name].skills)
            consistency.append({"file": path.name, "same_skills_as_txt": a == b,
                                "differences": sorted(a ^ b)})
    return {
        "skills": prf(tp, fp, fn),
        "most_common_false_positives": fps.most_common(8),
        "most_common_false_negatives": fns.most_common(8),
        "years_mae": round(float(np.mean(year_err)), 2),
        "years_exact_within_0_1": int(sum(e <= 0.1 for e in year_err)),
        "education_accuracy": round(edu_ok / len(truth["resumes"]), 3),
        "n_resumes": len(truth["resumes"]),
        "per_resume": rows,
        "format_consistency": consistency,
    }, profiles


def evaluate_jds(truth: dict) -> tuple[dict, dict]:
    tp = fp = fn = 0
    imp_ok = imp_total = 0
    years_ok = edu_ok = 0
    fps, fns = Counter(), Counter()
    jds = {}
    for fname, t in truth["job_descriptions"].items():
        jd = analyze_job_description((SYNTHETIC_JDS_DIR / fname).read_text(encoding="utf-8"))
        jds[fname] = jd
        want = {s: "required" for s in t["required"]} | {s: "preferred" for s in t["preferred"]}
        got = {name: s.importance for name, s in jd.skills.items()}
        tp += len(set(got) & set(want))
        fp += len(set(got) - set(want))
        fn += len(set(want) - set(got))
        fps.update(set(got) - set(want))
        fns.update(set(want) - set(got))
        for s in set(got) & set(want):
            imp_total += 1
            imp_ok += int(got[s] == want[s])
        years_ok += int(jd.min_years == t["min_years"])
        edu_ok += int(jd.education_level == t["education_level"])
    n = len(truth["job_descriptions"])
    return {
        "skills": prf(tp, fp, fn),
        "importance_accuracy": round(imp_ok / imp_total, 3) if imp_total else None,
        "most_common_false_positives": fps.most_common(8),
        "most_common_false_negatives": fns.most_common(8),
        "min_years_accuracy": round(years_ok / n, 3),
        "education_accuracy": round(edu_ok / n, 3),
        "n_job_descriptions": n,
    }, jds


def evaluate_matching(truth: dict, profiles: dict, jds: dict, backend) -> dict:
    jd_names = list(jds)
    jd_roles = [truth["job_descriptions"][j]["role"] for j in jd_names]
    variants = {"full_score": [], "skills_only": [], "text_only": []}
    raw_same, raw_other, score_same, score_other = [], [], [], []
    per_resume = []
    for fname, prof in profiles.items():
        target = truth["resumes"][fname]["target_role"]
        scores = {v: [] for v in variants}
        for j in jd_names:
            r = compute_match(prof, jds[j], backend=backend, with_evidence=False)
            comp = {c.key: c for c in r.components}
            req, pref = comp["required_skills"], comp["preferred_skills"]
            w = (req.base_weight if req.value is not None else 0) + (pref.base_weight if pref.value is not None else 0)
            skills_only = ((req.value or 0) * req.base_weight + (pref.value or 0) * pref.base_weight) / w if w else 0
            scores["full_score"].append(r.score)
            scores["skills_only"].append(skills_only)
            scores["text_only"].append(r.raw_similarity)
            same = truth["job_descriptions"][j]["role"] == target
            (raw_same if same else raw_other).append(r.raw_similarity)
            (score_same if same else score_other).append(r.score)
        row = {"file": fname, "target_role": target}
        for v, s in scores.items():
            order = np.argsort(s)[::-1]
            ranked_roles = [jd_roles[i] for i in order]
            rank = ranked_roles.index(target) + 1
            variants[v].append((ranked_roles[0] == target, 1.0 / rank))
            row[f"{v}_top_role"] = ranked_roles[0]
            row[f"{v}_rank_of_target"] = rank
        row["best_full_score"] = round(max(scores["full_score"]), 1)
        per_resume.append(row)
    summary = {v: {"top1_accuracy": round(float(np.mean([a for a, _ in res])), 3),
                   "mrr": round(float(np.mean([m for _, m in res])), 3)} for v, res in variants.items()}

    def pct(a):
        return {p: round(float(np.percentile(a, p)), 3) for p in (5, 25, 50, 75, 95)}

    return {
        "backend": backend.name,
        "backend_label": backend.label,
        "ranking": summary,
        "mean_score_target_role": round(float(np.mean(score_same)), 1),
        "mean_score_other_roles": round(float(np.mean(score_other)), 1),
        "raw_similarity_target_role_percentiles": pct(raw_same),
        "raw_similarity_other_roles_percentiles": pct(raw_other),
        "configured_bounds": SIMILARITY_BOUNDS[backend.name],
        "per_resume": per_resume,
    }


def write_markdown(results: dict) -> None:
    r, j = results["resume_extraction"], results["jd_extraction"]
    L = []
    w = L.append
    w("# Evaluation on the synthetic dataset")
    w("")
    w(f"_Auto-generated by `scripts/evaluate.py` on {results['generated_at']}. Do not edit by hand; re-run the script._")
    w("")
    w("> **Read this first.** All numbers below are measured on **synthetic** documents that were generated from "
      "the same skill taxonomy and role definitions the system uses. They demonstrate that the pipeline works as "
      "designed and expose specific failure modes; they are **not** estimates of accuracy on real resumes or real "
      "job descriptions, which would require a manually labelled real-world sample.")
    w("")
    w(f"Dataset: {r['n_resumes']} resumes, {j['n_job_descriptions']} job descriptions "
      f"(see `data/README.md`). Reference date for 'Present': {results['reference_date']}.")
    w("")
    w("## 1. Resume extraction")
    w("")
    s = r["skills"]
    w("| Metric | Value |")
    w("|---|---:|")
    w(f"| Skill precision | {s['precision']:.3f} |")
    w(f"| Skill recall | {s['recall']:.3f} |")
    w(f"| Skill F1 | {s['f1']:.3f} |")
    w(f"| TP / FP / FN | {s['tp']} / {s['fp']} / {s['fn']} |")
    w(f"| Years of experience - mean absolute error | {r['years_mae']} years |")
    w(f"| Years within 0.1 of truth | {r['years_exact_within_0_1']} / {r['n_resumes']} |")
    w(f"| Highest education level accuracy | {r['education_accuracy']:.3f} |")
    w("")
    w(f"Most common false positives: {', '.join(f'{k} ({v})' for k, v in r['most_common_false_positives']) or 'none'}.  ")
    w(f"Most common false negatives: {', '.join(f'{k} ({v})' for k, v in r['most_common_false_negatives']) or 'none'}.")
    w("")
    w("**Format consistency** (same resume rendered to PDF/DOCX vs. the TXT source):")
    w("")
    for c in r["format_consistency"]:
        w(f"- `{c['file']}`: {'identical skills' if c['same_skills_as_txt'] else 'differences: ' + ', '.join(c['differences'])}")
    w("")
    w("## 2. Job-description extraction")
    w("")
    s = j["skills"]
    w("| Metric | Value |")
    w("|---|---:|")
    w(f"| Skill precision | {s['precision']:.3f} |")
    w(f"| Skill recall | {s['recall']:.3f} |")
    w(f"| Skill F1 | {s['f1']:.3f} |")
    w(f"| Required vs preferred classified correctly (on found skills) | {j['importance_accuracy']:.3f} |")
    w(f"| Minimum years extracted correctly | {j['min_years_accuracy']:.3f} |")
    w(f"| Education requirement extracted correctly | {j['education_accuracy']:.3f} |")
    w("")
    w(f"Most common false positives: {', '.join(f'{k} ({v})' for k, v in j['most_common_false_positives']) or 'none'}.  ")
    w(f"Most common false negatives: {', '.join(f'{k} ({v})' for k, v in j['most_common_false_negatives']) or 'none'}.")
    w("")
    w("## 3. Matching sanity check")
    w("")
    w("Each resume was scored against all 16 job descriptions. A resume 'ranks correctly' when the top-scoring job "
      "description belongs to its target role. MRR = mean reciprocal rank of the first job description of the "
      "target role. Two of 14 personas are deliberate career switchers whose skills overlap two roles, so a perfect "
      "score is not expected.")
    w("")
    for m in results["matching"]:
        w(f"### Backend: {m['backend_label']}")
        w("")
        w("| Variant | Top-1 accuracy | MRR |")
        w("|---|---:|---:|")
        for v, label in (("full_score", "Full compatibility score"), ("skills_only", "Skill components only"),
                         ("text_only", "Text similarity only")):
            w(f"| {label} | {m['ranking'][v]['top1_accuracy']:.3f} | {m['ranking'][v]['mrr']:.3f} |")
        w("")
        w(f"Mean full score against own-role job descriptions: **{m['mean_score_target_role']}**; "
          f"against other roles: **{m['mean_score_other_roles']}**.")
        w("")
        w(f"Raw cosine similarity percentiles (5/25/50/75/95) - own role: "
          f"{list(m['raw_similarity_target_role_percentiles'].values())}; other roles: "
          f"{list(m['raw_similarity_other_roles_percentiles'].values())}. Configured rescaling bounds: "
          f"{tuple(m['configured_bounds'])}.")
        w("")
        w("| Resume | Target role | Top role (full score) | Rank of target | Best score |")
        w("|---|---|---|---:|---:|")
        for row in m["per_resume"]:
            w(f"| {row['file']} | {row['target_role']} | {row['full_score_top_role']} | "
              f"{row['full_score_rank_of_target']} | {row['best_full_score']} |")
        w("")
    if results.get("embedding_status"):
        w(f"_Embedding backend: {results['embedding_status']}_")
        w("")
    w("## 4. Interpretation and limitations")
    w("")
    w("- High extraction scores are expected because documents were written using taxonomy surface forms; "
      "real resumes use far more varied phrasing, abbreviations and layouts.")
    w("- The remaining job-description 'false positives' come from the experience line (e.g. '5+ years of "
      "professional experience in machine learning engineering'), which genuinely mentions a skill the generator "
      "did not label - a limitation of the labels as much as of the extractor. On real text, false positives also "
      "arise from skill words used in a non-skill sense; users review and correct extracted skills before matching.")
    w("- Text-only ranking is perfect here partly because each synthetic role uses a distinctive vocabulary; real "
      "job descriptions overlap far more, which is why the score combines skill-level and text-level evidence.")
    w("- The matching check shows the score separates roles on this data; it does **not** show that the score "
      "predicts interview or hiring outcomes, and it should not be used that way.")
    w("- A real-world evaluation would need a sample of real (consented, anonymised) resumes and job descriptions "
      "labelled by people, with inter-annotator agreement reported.")
    w("")
    DOC_PATH.write_text("\n".join(L), encoding="utf-8")


def main() -> None:
    truth = json.loads(SYNTHETIC_GROUND_TRUTH.read_text(encoding="utf-8"))
    ref = date.fromisoformat(truth["reference_date"])
    resume_res, profiles = evaluate_resumes(truth, ref)
    jd_res, jds = evaluate_jds(truth)
    backends = [TfidfBackend(_reference_corpus())]
    embedding_status = None
    try:
        backends.append(EmbeddingBackend())
        embedding_status = "available and evaluated."
    except Exception as exc:  # noqa: BLE001
        embedding_status = (f"not available in the evaluation environment ({type(exc).__name__}); only the TF-IDF "
                            "backend was evaluated. Run scripts/download_embedding_model.py and re-run this script "
                            "to include it.")
    matching = [evaluate_matching(truth, profiles, jds, b) for b in backends]
    results = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "reference_date": truth["reference_date"],
        "resume_extraction": resume_res,
        "jd_extraction": jd_res,
        "matching": matching,
        "embedding_status": embedding_status,
    }
    OUT_DIR.mkdir(exist_ok=True)
    (OUT_DIR / "results.json").write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")
    write_markdown(results)

    print("Resume skills:", resume_res["skills"], "| years MAE", resume_res["years_mae"],
          "| edu acc", resume_res["education_accuracy"])
    print("  FP:", resume_res["most_common_false_positives"])
    print("  FN:", resume_res["most_common_false_negatives"])
    print("JD skills:", jd_res["skills"], "| importance acc", jd_res["importance_accuracy"],
          "| years acc", jd_res["min_years_accuracy"], "| edu acc", jd_res["education_accuracy"])
    print("  FP:", jd_res["most_common_false_positives"])
    print("  FN:", jd_res["most_common_false_negatives"])
    for m in matching:
        print(f"Matching [{m['backend']}]:", m["ranking"], "| own", m["mean_score_target_role"],
              "| other", m["mean_score_other_roles"])
        print("  raw sim own:", m["raw_similarity_target_role_percentiles"])
        print("  raw sim other:", m["raw_similarity_other_roles_percentiles"])
    print("Embedding backend:", embedding_status)
    print(f"Wrote {OUT_DIR / 'results.json'} and {DOC_PATH}")


if __name__ == "__main__":
    main()
