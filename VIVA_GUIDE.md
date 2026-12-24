# 🎓 Skillora — Simple Viva Cheat Sheet

Use this short guide to answer examiner questions calmly and clearly in plain English!

---

## 1. 30-Second Project Introduction
> "My project is **Skillora: Smart Job Recommendation and Skill Gap Analyzer**. It helps students and freshers understand how strong their resume is, which jobs fit them best, what skills they are missing, and how to learn those skills week by week. First, we preprocessed and explored **1.34 million real LinkedIn job postings**. Every score is calculated using our own transparent Python rules (**60% skill overlap + 40% text similarity**) — **not** by an LLM."

---

## 2. Every File in One Simple Sentence

| File | What it does |
| :--- | :--- |
| `app.py` | Main entry file — Login/Signup, Home screen, and sidebar page menu (`st.navigation`). |
| `prepare_dataset.py` | **Data Science Step 1** — cleans 3 raw LinkedIn CSVs (6.2 GB) and saves `data/jobs_clean.csv` + `data/eda_stats.json`. |
| `parser.py` | Reads PDF (`pdfplumber`) and DOCX (`python-docx`) resumes, extracts skills using **spaCy PhraseMatcher**, and builds one common profile. |
| `analyzer.py` | All our own scoring logic: **100-pt Resume Score**, **60/40 Match Score**, **Skill Gap priority**, **What-If Simulator**, and **Weekly Roadmap**. |
| `services.py` | Reads `.env`/Secrets, manages **SQLite database** & salted password hashing, and calls Adzuna, YouTube, and Gemini APIs (with sample fallback). |
| `pdf_export.py` | Saves chart images (**Kaleido** with **Matplotlib fallback**) and creates both downloadable **fpdf2** PDFs. |
| `theme.py` | Simple helper for Light/Dark colors, 5 accent colors, header boxes, and colored skill badges. |
| `pages/0_Dataset_EDA.py` | Interactive EDA charts from the preprocessed LinkedIn dataset. |
| `pages/1_Profile.py` | Upload a resume OR fill a manual form — parsed resumes pre-fill the same form. |
| `pages/2_Dashboard.py` | Resume score gauge, scoring table, skill radar chart, matched/missing bar, and experience timeline. |
| `pages/3_Jobs.py` | Job recommendations (filters + apply links + score explanation) and Paste JD comparison. |
| `pages/4_Gaps_and_Roadmap.py` | Missing skills in priority order, YouTube tutorials, Gemini advice, What-If simulator, and week-by-week roadmap. |
| `pages/5_Downloads_Privacy.py` | Download Analysis Report PDF & Manual Resume PDF, view privacy notice, and delete account/data. |
| `pages/6_Settings.py` | Light/Dark mode, accent color, text size, default job source, study hours, and match weighting. |
| `tests/test_app.py` | 19 automated unit tests verifying every part works correctly. |

---

## 3. Top 15 Likely Viva Questions & Simple Answers

1. **Why did you use Streamlit?**
   It lets us build a clean, multipage interactive web app purely in Python with native Plotly chart support, which is ideal for a Data Science project.

2. **How did you handle the 6.2 GB Kaggle dataset without crashing RAM?**
   In `prepare_dataset.py`, we read the 3 CSV files **one row at a time (streaming)** using Python's `csv` module, joined them on `job_link`, computed EDA statistics across all rows, and saved a fast clean sample (`data/jobs_clean.csv` + `data/eda_stats.json`).

3. **How do you extract skills from a resume?**
   We use **spaCy's `PhraseMatcher` with `attr="LOWER"`** against our curated list of skills and aliases in `data/skills.json` (so `"ml"` becomes `"Machine Learning"` and `"js"` becomes `"JavaScript"`). We don't need to train a heavy custom ML model.

4. **How do you handle bad, empty, or scanned PDF resumes?**
   Before parsing, `parser.py` checks file extension, file size, empty bytes, corruption errors, password protection, and average characters per page. If a PDF has almost no selectable text, it tells the user it looks scanned and suggests uploading a text PDF or using the manual form.

5. **How does the Resume Score (0–100) work?**
   It follows 6 transparent, documented rules: **Skills & Breadth (25)** + **Experience Depth (25)** + **Projects (20)** + **Education & Branch (15)** + **Certifications (10)** + **Profile Completeness (5)** = **100 points**.

6. **How is the Job Match Score calculated?**
   $$\text{Match Score} = 0.60 \times \text{Skill Overlap \%} + 0.40 \times \text{Text Similarity \%}$$
   * Skill Overlap = `(matched skills ÷ required skills) × 100`.
   * Text Similarity = cosine similarity between the profile text and job description.

7. **How is Text Similarity calculated?**
   It uses **Sentence Transformers (`all-MiniLM-L6-v2`)** when installed locally to compare meaning using embeddings. On lightweight cloud servers where PyTorch is too large, it automatically falls back to **scikit-learn TF-IDF cosine similarity**, and clearly labels which engine ran in the UI.

8. **Did you use Gemini AI (LLM) to calculate match scores?**
   **No.** All scores, rankings, skill gaps, and roadmaps are calculated by **our own Python code** in `analyzer.py`. Gemini is only used to write short encouraging mentoring advice.

9. **How do you protect user privacy?**
   Before calling Gemini, `sanitize_for_llm()` removes the user's **name, email, phone number, and raw resume text**. Users can also view what is stored and permanently delete their account and data from the **Downloads & Privacy** page.

10. **How are passwords stored safely?**
    Never in plain text! Each password gets a random 16-byte salt and is hashed using **PBKDF2-HMAC-SHA256** (200,000 iterations) in `services.py`.

11. **What happens if an API key is missing or fails?**
    Skillora never crashes — it automatically falls back to curated sample data (`data/sample_data.json`) and displays a clear **"Sample Data Mode"** warning in the UI.

12. **Why do you use both Adzuna API and the LinkedIn dataset?**
    During EDA, we found the LinkedIn dataset only covers **US, UK, Canada, and Australia** — no India jobs. Adding the **Adzuna API (`country="in"`)** gives live Indian job listings too!

13. **How do you put charts inside the downloadable PDF?**
    We convert Plotly charts to PNG images using **Kaleido**, and if Chrome/Kaleido isn't available on a machine, we automatically fall back to **Matplotlib** to draw the same chart, then embed it with **`fpdf2`**.

14. **Why do only manual-entry users get a Generated Resume PDF?**
    Users who uploaded an existing resume already have their own PDF/DOCX file, while manual-entry users typed their details from scratch so Skillora generates a clean formatted resume PDF for them. Every user gets the **Analysis Report PDF**.

15. **How did you test your project?**
    We wrote **19 automated unit tests** in `tests/test_app.py` using `pytest`, covering file validation, scanned PDF detection, spaCy extraction, scoring math, 60/40 formula, gap priority, roadmap generation, PII stripping, password hashing, SQLite CRUD/deletion, and PDF export.
