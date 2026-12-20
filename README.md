# ResuGlyph — AI-Powered Resume & Job Description Matcher

A full-stack, responsive web application built with **Python, Flask, MySQL, scikit-learn, NLTK, and PyMuPDF** that helps job seekers analyze their PDF resumes against target job descriptions using real NLP-based matching and categorized skills analysis.

> **Transparency Note:** Similarity scores calculated by this application measure **lexical and textual alignment** between a resume and a job description via TF-IDF vectorization and cosine similarity. They do **not** predict hiring probability.

---

## Features

- **User Authentication & Security**
  - Registration, login, and logout with **PBKDF2-SHA256** salted password hashing.
  - Secure HTTP-only, SameSite session cookies with configurable lifetime.
  - **CSRF protection** on every form and AJAX request via `Flask-WTF`.
  - Complete **user-level data isolation** — users can only view or delete their own analyses.
  - Security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`).

- **PDF Resume Extraction & Review**
  - Drag-and-drop PDF upload with file extension, size, and `%PDF-` magic-byte header validation.
  - Real-time text extraction powered by **PyMuPDF (`fitz`)**.
  - **Live text preview** before analysis so users can inspect what was extracted.
  - Graceful detection of **scanned/image-only PDFs** with clear OCR guidance, plus encrypted and corrupted PDF handling.
  - Privacy-first handling: uploaded PDFs are saved temporarily under UUID filenames and **deleted immediately** after extraction; raw resume text is not persisted in MySQL.

- **Genuine NLP Matching Engine**
  - Modular text preprocessing pipeline (normalization, tech-aware tokenization preserving terms like `C++`, `C#`, `Node.js`, `CI/CD`, NLTK stop-word removal, and WordNet lemmatization with offline fallback).
  - **TF-IDF vectorization** (unigrams + bigrams, sublinear term frequency) using `scikit-learn`.
  - **Cosine similarity** calculation producing a deterministic, non-hardcoded `0–100%` alignment score.
  - Top weighted **overlapping** terms and **missing** high-importance JD terms extracted directly from the TF-IDF vectors.

- **Categorized Skills Analysis**
  - Maintainable dictionary (`nlp/skills_dictionary.py`) covering **91 technical skills** across 7 domains:
    - Programming Languages (`Python`, `Java`, `C`, `C++`, `JavaScript`, `TypeScript`, `SQL`, etc.)
    - Web & Frontend (`HTML`, `CSS`, `React`, `Bootstrap`, `REST API`, etc.)
    - Backend & Frameworks (`Flask`, `Django`, `FastAPI`, `Node.js`, `Spring Boot`, etc.)
    - Databases (`MySQL`, `PostgreSQL`, `MongoDB`, `DBMS`, `Redis`, etc.)
    - AI, ML & Data Science (`Machine Learning`, `Deep Learning`, `NLP`, `scikit-learn`, `Pandas`, etc.)
    - CS Fundamentals (`Data Structures`, `Algorithms`, `Operating Systems`, `Computer Networks`, `OOP`, etc.)
    - Cloud, DevOps & Tools (`Git`, `Docker`, `Kubernetes`, `AWS`, `Linux`, `CI/CD`, etc.)
  - Identifies **matching**, **missing**, and **additional** skills, plus per-category breakdowns.
  - Boundary-aware matching prevents false positives (e.g., `JavaScript` does not falsely trigger `Java`, and `C++` does not falsely trigger `C`).

- **Premium SaaS Dashboard & History**
  - Clean navy, white, indigo, and violet responsive UI built with Bootstrap 5 + custom CSS + Chart.js.
  - **Dashboard:** KPI summaries, alignment & skill coverage trend chart, most frequent skill gaps, recent analyses table.
  - **Results Report:** Circular similarity & skill coverage gauges, domain-stacked bar chart, TF-IDF term analysis, actionable recommendations, printable layout, and one-time extracted text review.
  - **History:** Search by job title/company, sort by date or score, view full past reports, and delete records via confirmation modal.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| **Backend** | Python 3.11+, Flask 3, Flask-SQLAlchemy, Flask-WTF (CSRF), Flask-CORS |
| **Database** | MySQL 8.0+ (SQLAlchemy ORM with PyMySQL or mysql-connector-python) |
| **NLP & PDF** | scikit-learn (TF-IDF, Cosine Similarity), NLTK, PyMuPDF (`fitz`) |
| **Frontend** | HTML5, CSS3, JavaScript (ES6+), Bootstrap 5, Bootstrap Icons, Chart.js |
| **Security** | Werkzeug PBKDF2-SHA256 hashing, CSRFProtect, ORM parameterized queries, UUID temp uploads |

---

## Project Folder Structure

```text
ai-resume-matcher/
├── app.py                     # Flask application factory & entry point
├── config.py                  # Environment-based configuration classes
├── models.py                  # SQLAlchemy ORM models (User, Analysis)
├── schema.sql                 # Standalone MySQL 8.0 DDL script
├── requirements.txt           # Python dependencies
├── .env.example               # Template environment configuration (no secrets)
├── .gitignore
├── README.md
├── routes/
│   ├── __init__.py
│   ├── auth.py                # Register, login, logout, login_required guard
│   ├── main.py                # Landing page, dashboard, /health check
│   └── analysis.py            # Upload preview API, analyze, results, history, delete
├── services/
│   ├── __init__.py
│   ├── file_service.py        # Upload validation & auto-deleting temp context manager
│   ├── pdf_extractor.py       # PyMuPDF text extraction & scanned/OCR detection
│   └── recommendation_service.py  # Actionable suggestions from real NLP output
├── nlp/
│   ├── __init__.py
│   ├── text_preprocessor.py   # Tokenization, NLTK stop-words & lemmatization
│   ├── skills_dictionary.py   # Maintainable categorized skills + aliases
│   ├── skills_analyzer.py     # Boundary-safe skill extraction & comparison
│   └── matcher.py             # TF-IDF vectorization & cosine similarity engine
├── templates/
│   ├── base.html
│   ├── index.html             # Landing page
│   ├── dashboard.html         # Analytics dashboard
│   ├── analyze.html           # Upload & JD input studio
│   ├── results.html           # Full visual match report
│   ├── history.html           # Searchable/sortable history
│   ├── auth/
│   │   ├── login.html
│   │   └── register.html
│   └── errors/
│       └── error.html         # Custom 400/404/413/500 page
├── static/
│   ├── css/style.css          # SaaS design system stylesheet
│   └── js/main.js             # Dropzone, live preview, modals, validation
├── uploads/                   # Temporary processing directory (auto-cleaned, never served)
└── tests/
    └── test_app.py            # Comprehensive automated test suite
```

---

## Installation & Setup

### 1. Clone / Navigate to the Project Directory
```bash
cd ai-resume-matcher
```

### 2. Create and Activate a Virtual Environment
**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 4. Download NLTK Corpora
```bash
python -c "import nltk; [nltk.download(p) for p in ('stopwords', 'punkt', 'punkt_tab', 'wordnet')]"
```
*(The preprocessing module also includes a curated offline stop-word fallback so it continues working even without internet access.)*

---

## MySQL Database Setup

1. Ensure **MySQL Server 8.0+** is installed and running.
2. Create the database and tables using the included `schema.sql`:
   ```bash
   mysql -u root -p < schema.sql
   ```
   Or execute the SQL statements inside MySQL Workbench / CLI:
   ```sql
   CREATE DATABASE IF NOT EXISTS resume_matcher_db
     CHARACTER SET utf8mb4
     COLLATE utf8mb4_unicode_ci;
   ```
   *(SQLAlchemy will also automatically create missing tables on app startup via `db.create_all()` if the database exists and credentials are valid.)*

---

## Environment Configuration

Copy `.env.example` to `.env` and fill in your local credentials:

**Windows (PowerShell):**
```powershell
Copy-Item .env.example .env
```

**macOS / Linux:**
```bash
cp .env.example .env
```

Edit `.env`:
```env
FLASK_ENV=development
SECRET_KEY=generate-a-long-random-hex-string

DB_DRIVER=pymysql
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_actual_mysql_password
DB_NAME=resume_matcher_db
```

To generate a strong `SECRET_KEY`:
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

*(Never commit `.env` to version control — it is already excluded in `.gitignore`.)*

---

## Running the Application

```bash
python app.py
```

Open your browser and visit:
```
http://127.0.0.1:5000
```

You can verify database connectivity anytime at:
```
http://127.0.0.1:5000/health
```

---

## Running Automated Tests

The test suite (`tests/test_app.py`) validates NLP preprocessing, skills analysis, TF-IDF matching, real PDF extraction, scanned/invalid PDF handling, authentication, multi-user data isolation, history search/sort, and database error handling:

```bash
python -m unittest discover -s tests -v
```

---

## How the NLP Matching Algorithm Works

1. **Text Extraction (`services/pdf_extractor.py`)**
   - Reads the uploaded PDF via PyMuPDF (`fitz`).
   - Validates `%PDF-` magic bytes, rejects password-protected or corrupt files, and detects scanned/image-only PDFs with insufficient selectable text.

2. **Preprocessing (`nlp/text_preprocessor.py`)**
   - Strips URLs and email addresses to avoid inflating scores with noise.
   - Lowercases and applies a tech-aware regex tokenizer that preserves symbols such as `c++`, `c#`, `node.js`, `scikit-learn`, and `ci/cd`.
   - Removes English stop words (NLTK + resume/JD boilerplate) and applies WordNet lemmatization when available.

3. **TF-IDF Vectorization & Cosine Similarity (`nlp/matcher.py`)**
   - Builds a TF-IDF matrix over `[resume_clean, jd_clean]` using unigrams and bigrams (`ngram_range=(1, 2)`) with sublinear term frequency scaling (`sublinear_tf=True`).
   - Computes cosine similarity between the two document vectors:
     $$\text{similarity}(\mathbf{r}, \mathbf{j}) = \frac{\mathbf{r} \cdot \mathbf{j}}{\|\mathbf{r}\|\,\|\mathbf{j}\|} \times 100\%$$
   - Ranks overlapping terms by $\sqrt{w_{r,t} \cdot w_{j,t}}$ and missing JD terms by $w_{j,t}$ so users see *why* they received their score.

4. **Skills Analysis (`nlp/skills_analyzer.py`)**
   - Matches normalized resume and JD text against pre-compiled boundary-safe regex patterns derived from `nlp/skills_dictionary.py`.
   - Computes:
     - **Matching Skills:** `Resume ∩ JD`
     - **Missing Skills:** `JD − Resume`
     - **Additional Skills:** `Resume − JD`
     - **Skill Match Rate:** $\frac{|\text{Matching}|}{|\text{JD Skills}|} \times 100\%$

---

## Database Schema

**`users`**
- `id` (INT, PK, AUTO_INCREMENT)
- `name` (VARCHAR 120)
- `email` (VARCHAR 180, UNIQUE, INDEX)
- `password_hash` (VARCHAR 255)
- `created_at` (DATETIME)

**`analyses`**
- `id` (INT, PK, AUTO_INCREMENT)
- `user_id` (INT, FK → `users.id`, ON DELETE CASCADE, INDEX)
- `job_title` (VARCHAR 180)
- `company_name` (VARCHAR 180)
- `similarity_score` (FLOAT)
- `skill_match_rate` (FLOAT)
- `matching_skills` (JSON)
- `missing_skills` (JSON)
- `additional_skills` (JSON)
- `resume_filename` (VARCHAR 255 — sanitized display name only)
- `extraction_status` (VARCHAR 40)
- `resume_word_count`, `jd_word_count`, `page_count` (INT)
- `top_matching_terms`, `top_missing_terms`, `recommendations` (JSON)
- `created_at` (DATETIME, INDEX)

---

## Future Improvements

- **OCR Integration:** Optional Tesseract OCR pipeline for scanned image-only PDFs.
- **Semantic Matching:** Hybrid scoring combining TF-IDF with Sentence-Transformers embeddings to capture semantic synonyms (e.g., *built microservices* ↔ *distributed backend architecture*).
- **DOCX Resume Support:** Add `python-docx` parsing alongside PDF.
- **Resume Section Parsing:** Weight matches in *Skills* and *Experience* differently from *Hobbies*.
- **Exportable PDF Reports:** Server-side generation of downloadable analysis summaries.
- **Rate Limiting & Email Verification:** Flask-Limiter and verification tokens for public deployment.
"# Resume_Job_Matcher" 
