# User guide

This guide walks through Career Compass page by page. To start the app, run `streamlit run app.py` from the `career-compass` folder (see the [README](../README.md#quick-start)).

## Sidebar

- **Session status:** whether a profile is confirmed, the current job, and the latest score.
- **Text-similarity method:**
  - *Auto* uses sentence embeddings if they're installed and the model has been downloaded, and TF-IDF otherwise. The active method is shown under the selector.
  - *TF-IDF only* is fastest.
- **Clear this session:** forgets the resume, job description and results held in memory. Saved analyses aren't affected; manage those on the Career Dashboard.

## 1. Resume Analysis

1. Choose a source:
   - **Upload a file:** PDF (text-based), DOCX or TXT, up to 5 MB.
   - **Paste text:** paste the text, then click **Use this text**.
   - **Use a synthetic sample:** pick one of 14 fictional resumes, then click **Load sample**.
2. Open **Extracted text** and check it. Multi-column PDFs can come out in the wrong order, so fix anything important. Then click **Extract information**.
3. Review **Extracted profile**:
   - **Skills:** remove false detections and add missing ones. Type a name and press Enter to add a skill that isn't in the list; it's kept as a custom skill.
   - **Years of professional experience:** calculated from your employment dates, with overlapping jobs counted once. Correct it if needed.
   - **Highest education level.**
4. Click **Confirm profile**.

The tabs below the form show what was found:
- **Skills:** category, section, the evidence line, and whether each skill is *demonstrated* (mentioned in experience or projects) or only listed.
- **Experience:** each detected role and its dates.
- **Education & certifications.**
- **Projects.**
- **Detected sections:** the raw text of each section.

## 2. Job Match & Gaps

1. Paste, upload or load a sample job description, then click **Analyse job description**.
2. Check **Job requirements**:
   - Move skills between **Required** and **Preferred** if the job description was ambiguous.
   - Set the minimum years and education. Use 0 or *Not specified* if the job doesn't state them; that component is then left out of the score.
   - **Why were these skills detected?** shows the job description line behind each skill.
3. Click **Run match**.

### Reading the results

- **Gauge:** the overall score and its band. The disclaimer underneath matters: this is a similarity indicator, not a hiring probability.
- **Score components:** each component's 0–100 value and the weight actually used. **How this score was calculated** shows the arithmetic.
- **Skill comparison:**
  - ✅ named in your resume
  - 🟢 implied by a more specific skill you have (PostgreSQL → SQL)
  - 🟡 a related skill from the same family (TensorFlow for PyTorch)
  - ❌ not found
- **Learning priorities:** gaps ordered required-missing → required-partial → preferred-missing → preferred-partial, each with focus topics, a portfolio project idea and resources. **Add all to learning plan** copies them to the dashboard. Skills already in your plan keep their status.
- **Strengths:** requirements you meet, with evidence, plus additional skills the job doesn't mention.
- **Evidence map:** each requirement line next to your closest resume line. ⚠️ marks requirements with no close match. If you genuinely have that experience, consider describing it explicitly. Never add experience you don't have.
- **Save & export:**
  - **Save analysis** stores the derived data (never your resume text).
  - Download the **career readiness report** as Markdown or PDF.

## 3. Role Comparison

Select sample job descriptions and/or upload your own, then click **Compare**. You get:
- the scores ranked;
- each component per job;
- a **coverage heatmap** (✓ have · ~ related · ✗ missing · blank = not requested);
- **Recurring gaps:** the skills most often required across the selected jobs that you don't have. This is a good shortlist if you're targeting several similar roles.

Uploaded job descriptions here are analysed without the manual review step, so check important ones on the Job Match page.

## 4. Career Dashboard

- **Skill profile:** skills by category, split into demonstrated vs listed-only, and the listed-only skills worth backing up with evidence.
- **Saved analyses:**
  - a score history chart;
  - a table of saved analyses;
  - **Open a saved analysis** shows its component breakdown and the skills that were missing at the time;
  - **Delete this analysis.**
- **Learning plan:** set each item's status (*Not started*, *In progress*, *Done*), add notes, or tick **Remove**, then click **Save changes**. A progress bar shows completion.
- **Your data:** what's stored, **Export all my data (JSON)**, and **Delete all saved data** (needs a confirmation tick).

## 5. Skill Market Trends

> The bundled postings are **synthetic**. Their trends were written into the data generator as assumptions, so they don't describe the real market.

- **Role:** filter every view by role.
- **Most requested skills:** share of postings mentioning each skill. If your profile is confirmed, your skills are highlighted.
- **Trends over time:** quarterly share for the skills you choose, plus the fastest rising and declining skills (least-squares slope in percentage points per year).
- **Skill co-occurrence:** of the postings mentioning the row skill, the share that also mention the column skill.
- **Role clusters:** k-means on the postings' skill profiles, with k chosen by silhouette score, and each cluster described by its top skills and roles.

To analyse real data, upload a CSV under **Data source** with at least `posting_id, posted_date, role, description`. Only use data you're licensed to analyse.

## Troubleshooting

| Problem | Fix |
|---|---|
| "Very little text could be extracted" | The PDF is probably scanned or image-only. Paste the text or upload a DOCX/TXT. |
| Skills missing | Add them in the review form. If it's a common skill, consider adding it to `data/reference/skills_taxonomy.json`. |
| Experience shows "Not found" | Use date ranges like `Jan 2021 – Present` or `2019 – 2022` on job lines, or enter the years manually. |
| Sidebar says TF-IDF though embeddings are installed | Run `python scripts/download_embedding_model.py`, then restart the app. |
| Market page slow the first time | Skills are extracted from about 1,400 postings once (around 10 s), then cached. |
