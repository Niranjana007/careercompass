# Responsible use, privacy and limitations

## Intended use

Career Compass is a **self-assessment tool for job seekers**. It helps someone understand a job description, see how their own resume lines up with it, and decide what to learn next.

## Not intended for

- **Automated screening, ranking or rejection of candidates** by employers or recruiters. The score hasn't been validated against job performance or hiring outcomes. Using it to make decisions about other people could be unfair and, in many jurisdictions, may fall under regulation of automated decision-making in employment.
- Predicting whether someone will be shortlisted, interviewed or hired.
- Judging a person's overall ability or worth. The tool sees only the words in two documents.

## What the score is

- A weighted similarity indicator with a documented method ([SCORING_METHOD.md](SCORING_METHOD.md)).
- Its weights are design choices, not learned from outcomes.
- It's always shown with its component breakdown, so a single number never stands alone.

## Fairness considerations

- The system uses **no** demographic information. It doesn't infer or score name, gender, age, nationality, photo or address. Contact details are extracted only so the UI can show what was detected; they're never scored, stored or reported.
- Rule-based extraction favours conventional phrasing and standard section headings. People with non-traditional resumes, career breaks, non-English terminology or unusual layouts may get lower extraction quality. That's why every extracted field can be corrected before scoring.
- Experience is measured as total professional time from date ranges. It doesn't penalise career gaps directly, but it also doesn't credit relevant unpaid, volunteer or academic experience unless the user enters it.
- The taxonomy reflects tech and data roles and the author's judgement about aliases, implications and substitutable skills. Those judgements are visible in `data/reference/skills_taxonomy.json` and open to challenge.

## Privacy and data retention

| Data | Where it goes | Retention |
|---|---|---|
| Uploaded file, resume text | Memory only (Streamlit session) | Until *Clear this session*, a new resume, or the browser session ends. Never written to disk. |
| Name, contact details | Memory only, for display | Never stored, never in reports |
| Saved analysis | Local SQLite (`storage/`): skills, years, education level, score breakdown, job description. All resume-quoted snippets are removed and remaining strings are redacted. | Until you delete it (per item, or *Delete all saved data*) |
| Learning plan | Local SQLite | Until you delete it |
| Market postings | Read from CSV; uploaded CSVs are held in memory | Session only |

Other safeguards:
- Data can be exported in full as JSON (Career Dashboard → *Your data*).
- Models run locally. The app makes no outbound calls with user data.
- Streamlit's usage statistics are disabled in `.streamlit/config.toml`.
- `storage/` is git-ignored.

If you deploy the app for other people:
- add authentication;
- keep each user's data separate (the current database is single-user);
- use HTTPS;
- publish a privacy notice and a retention policy.

## Known limitations

- **Parsing:** multi-column layouts, tables, headers and footers, text inside images, and scanned PDFs (there's no OCR).
- **Extraction:** skills outside the taxonomy, or phrased unusually, are missed. Ambiguous words can be false positives; the guards for `R`, `C`, `Go`, `Excel`, `Spark`, nested phrases and short acronyms reduce but don't eliminate these.
- **Job descriptions:** often ambiguous about what's required versus preferred, and may state experience in several places.
- **Scoring:** treats all skills in a tier equally, ignores depth and recency of experience, achievements, seniority and domain fit.
- **Text similarity:** rewards shared vocabulary and can be gamed by keyword stuffing. That's one reason it carries only 15% of the weight.
- **Recommendations:** general guidance from a curated file, not personalised career advice. There are no time estimates, because learning time varies widely between people.
- **Evaluation:** measured only on synthetic data generated from the same taxonomy, so the results are optimistic ([EVALUATION.md](EVALUATION.md)).
- **Market trends:** the bundled trends are generator assumptions, not facts about the labour market.
