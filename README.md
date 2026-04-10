# Hush Hush Recruiter

An end-to-end automated recruitment platform that discovers top developer talent from public APIs, screens them through a behavioral assessment, and evaluates their technical skills via a sandboxed coding examination — all connected through automated email notifications at every stage.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Architecture](#architecture)
3. [Module 1 — ML Candidate Discovery Pipeline](#module-1--ml-candidate-discovery-pipeline)
4. [Module 2 — Behavioral Test Portal](#module-2--behavioral-test-portal)
5. [Module 3 — Coding Exam Portal](#module-3--coding-exam-portal)
6. [Database Schemas](#database-schemas)
7. [Email Notification System](#email-notification-system)
8. [Tech Stack](#tech-stack)
9. [Prerequisites](#prerequisites)
10. [Installation and Setup](#installation-and-setup)
11. [Environment Variables](#environment-variables)
12. [Project Structure](#project-structure)
13. [How It All Connects](#how-it-all-connects)

---

## Project Overview

**Hush Hush Recruiter** solves the problem of identifying, screening, and hiring skilled developers at scale. Rather than waiting for candidates to apply, this platform proactively mines public developer profiles from GitHub and StackOverflow, uses machine learning to identify the most promising individuals, and then guides them through a multi-stage evaluation pipeline.

The recruitment flow works as follows:

1. **Discover** — Async Python scripts collect developer data from GitHub (profiles, repositories, follower counts) and StackOverflow (reputation scores). This raw data is cleaned, transformed, and fed into a KMeans clustering model that segments developers by activity and influence. A Logistic Regression classifier then predicts which cluster new developers belong to, and the system selects the top 5 candidates based on repository count within the high-potential cluster.

2. **Screen** — Shortlisted candidates receive an automated email invitation to complete a behavioral assessment. The behavioral test portal presents 10 workplace scenario-based questions with scored multiple-choice options. Based on total score, candidates receive an interpretation of their behavioral profile and, if they pass (score ≥ 40), a unique passkey for the next round.

3. **Evaluate** — Candidates who pass the behavioral test use their passkey to access a timed coding examination. They solve programming challenges (data analysis, math, string processing) in a browser-based code editor. Their code executes inside isolated Docker containers for security. An HR dashboard allows recruiters to review submissions, schedule interviews, and send selection emails.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                    MODULE 1: ML CANDIDATE DISCOVERY                 │
│                         (code/ML_model/)                            │
│                                                                     │
│   GitHub API ──► github.py ──┐                                      │
│   GitHub API ──► github_followers.py ──┤  Raw CSVs                  │
│   GitHub API ──► github_repos.py ──────┤    │                       │
│   StackOverflow API ──► stackoverflow.py ──┘    │                   │
│                                                 ▼                   │
│                                        Data Cleaning &              │
│                                        Yeo-Johnson Transform        │
│                                                 │                   │
│                                                 ▼                   │
│                                        Clusters.py (KMeans)         │
│                                                 │                   │
│                                                 ▼                   │
│                                        train_test.py                │
│                                        (Logistic Regression)        │
│                                                 │                   │
│                                                 ▼                   │
│                                        predictoin.py                │
│                                        (Top 5 Candidates)           │
│                                                 │                   │
│                                                 ▼                   │
│                                        notification_service.py      │
│                                        (Mailtrap SMTP)              │
└─────────────────────────────────┬───────────────────────────────────┘
                                  │ Email with invitation
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                 MODULE 2: BEHAVIORAL TEST PORTAL                    │
│                    (code/behavioral_portal/)                         │
│                                                                     │
│   Frontend (HTML/JS/CSS) ◄──► Flask Backend (REST API)              │
│          │                          │                               │
│          │    Questions, Options,   │                               │
│          │    Answers, Scores       │                               │
│          │                          ▼                               │
│          │                    MySQL Database                        │
│          │                    (7 tables)                            │
│          │                          │                               │
│          │                          ▼                               │
│          │              Score ≥ 40 → PASS + Passkey email           │
│          │              Score < 40 → FAIL + Thank you email        │
│          │                                                         │
│          └──► HR Admin Panel (CRUD questions, view reports)        │
└─────────────────────────────────┬──────────────────────────────────┘
                                  │ Passkey (e.g., PASS060)
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                   MODULE 3: CODING EXAM PORTAL                      │
│                       (coding-portal/)                               │
│                                                                     │
│   Student Login (passkey) ──► Identify (name, email)                │
│          │                                                          │
│          ▼                                                          │
│   Timed Coding Exam (3 random questions from 10)                    │
│          │                                                          │
│          ├──► Code Editor (Python)                                  │
│          ├──► Run (Docker sandbox execution)                        │
│          └──► Submit (auto-evaluated against test cases)            │
│                                                                     │
│   HR Dashboard ──► View submissions, scores                         │
│                ──► Schedule interviews (email sent)                  │
│                ──► Mark selected (email sent)                        │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Module 1 — ML Candidate Discovery Pipeline

**Location:** `code/ML_model/`

### Design Pattern

All data source classes inherit from an abstract base class `DataSource` (defined in `data_source.py`), which enforces implementation of a `get_data()` method. This provides a consistent interface for all data collection scripts.

### Data Collection (Async I/O)

All API calls use `aiohttp` with `asyncio` for concurrent, non-blocking HTTP requests, making the data collection significantly faster than sequential calls.

**`github.py`** — Fetches basic user profiles from the GitHub Users API across multiple pages (`?per_page=100`). Saves raw user data to `githubData.csv`.

**`github_followers.py`** — For each user retrieved, fetches their detailed profile (which includes follower count, public repo count, etc.) by hitting each user's individual API URL. Outputs `followers_url.csv` with columns: `login`, `followers_count`, `public_repos`. Uses GitHub Personal Access Token for higher rate limits.

**`github_repos.py`** — Fetches all public repositories for each user via their `repos_url`. Collects repo-level metadata (language, forks, size, watchers, etc.) and outputs `new_repo_data.csv`.

**`stackoverflow.py`** — Collects top users by reputation from StackOverflow's API, paginating through 9 pages. Uses URL chunking (`split_urls`) to batch requests. Outputs `stackoverflow_data.csv`.

### Data Transformation

The collected data undergoes several transformations before modeling (done externally / in notebooks, with intermediate CSVs stored in `github_data_set/`):

- Merging GitHub user data with repo-level data (`final_merged_data.csv`)
- Applying Yeo-Johnson power transformations to normalize skewed features: `followers`, `forks`, `size`, `watchers_count` → producing columns like `followers_yeoJohonson`, `forks_yeojohnson`, etc.
- One-hot encoding of programming languages (`language_*` columns)
- The transformed data is saved as `final_transform2(in).csv` and `Clustered_data_.csv`

### Clustering (`Clusters.py`)

- Uses `StandardScaler` to normalize four key features: `followers_yeoJohonson`, `forks_yeojohnson`, `size_yeojohnson`, `watchers_count_yeojohnson`
- Applies **KMeans clustering** with `n_clusters=2` and `random_state=50`
- Evaluates cluster quality using the **Silhouette Score** (achieved ~0.32 with 2 clusters after removing language columns)
- Cluster analysis showed meaningful separation: Cluster 0 = high-activity developers, Cluster 1 = lower-activity developers
- Language columns were dropped after clustering as they reduced silhouette score
- Output: `Clustered_data_for_classfication.csv` with cluster labels

### Classification (`train_test.py`)

- Trains a **Logistic Regression** model on the 4 transformed features to predict cluster membership
- 80/20 train-test split with `random_state=42`
- Features are re-scaled using `StandardScaler`
- Model and scaler are serialized together using `pickle` → `model.pkl`
- Outputs accuracy score, confusion matrix, and classification report

### Prediction (`predictoin.py`)

- Loads the saved `model.pkl` (model + scaler)
- Applies the model to a new dataset (`new_data_with_consistent_emails.csv`) containing previously unseen GitHub users
- Filters for Cluster 0 (high-potential) candidates
- Groups by `owner_login`, counts repos per user, and selects the **top 5 candidates** by repository count
- Merges email addresses for the final shortlist

### Notification (`notification_service.py`)

- Sends personalized recruitment emails to the top 5 candidates
- Uses **Mailtrap SMTP** (sandbox email testing service) on port 2525 with TLS
- Each email is personalized with the candidate's GitHub username and repo count
- Includes a 12-second delay between emails to avoid rate limiting
- Email content announces the candidate's shortlisting for a Data Analyst role

---

## Module 2 — Behavioral Test Portal

**Location:** `code/behavioral_portal/`

### Backend (`behavioral_test_backend/app.py`)

A **Flask** REST API with the following features:

**Candidate Flow:**
- `GET /questions` — Returns all active behavioral test questions with their options
- `POST /submit` — Accepts candidate info (name, email) and answers; calculates total score; stores results; generates a sequential passkey (PASS060, PASS061, ...); maps score to an interpretation; sends pass/fail email automatically

**HR Admin Panel (session-based authentication):**
- `POST /hr/register` — Register new HR users (passwords hashed with PBKDF2-SHA256)
- `POST /hr/login` / `POST /hr/logout` — Session-based HR authentication
- Full CRUD on questions (`/admin/questions`), options (`/admin/questions/<id>/options`, `/admin/options/<id>`), and interpretations (`/admin/interpretations`)
- `GET /admin/reports` — Comprehensive candidate report with scores and interpretations

**Score Interpretation Ranges:**
| Score Range | Interpretation |
|---|---|
| 0–10 | Needs development in key behavioral competencies |
| 11–30 | Solid foundational skills with growth potential |
| 31–40 | Strong behavioral competencies |
| 41–50 | Excellent proficiency across all competencies |

**Passing threshold:** Score ≥ 40 triggers an email with a unique passkey for the coding exam. Score < 40 sends a polite rejection email.

### Frontend (`behavioral_test_frontend/`)

A vanilla **HTML + CSS + JavaScript** single-page application:

- Step 1: Candidate enters name and email
- Step 2: Description page explaining the test format (20-minute duration)
- Step 3: Timed assessment with 10 workplace scenario questions, progress bar, previous/next navigation, and auto-submit on timer expiry
- Step 4: Thank-you confirmation page

### Questions (`questions.json`)

The test includes 10 scenario-based behavioral questions covering workplace situations such as handling missed deadlines, responding to criticism, managing conflict, adapting to new tools, and dealing with ambiguous instructions. Each question has 4 options scored from 0 to 5.

### Database Setup Scripts

- `schema.sql` — Creates the MySQL database and all 7 tables (candidates, questions, options, answers, interpretations, results, hr_users) with seed data
- `populate_db.py` — Populates questions and options from `questions.json`
- `insert_interpretation.py` — Inserts score interpretation ranges from `interpretations.json`
- `import_data.py` — Combined import script that loads questions, interpretations, and creates a default HR admin user

---

## Module 3 — Coding Exam Portal

**Location:** `coding-portal/`

### Backend (`app.py`)

A **Flask** application using **SQLAlchemy** with MySQL:

**Student Flow:**
1. `POST /student_login` — Validates the one-time-use passkey (from the behavioral test). Each passkey can only be used once.
2. `GET /identify` + `POST /identify` — Collects student name and email; records exam start time
3. `GET /exam` — Presents 3 randomly selected questions from a pool of 10, with a configurable timer (default 60 minutes)
4. `POST /run/<question_id>` — Executes code in a Docker sandbox and returns test case results (pass/fail per test)
5. `POST /submit/<question_id>` — Final submission; evaluates all test cases and records results
6. `GET /finish` — Exam completion page

**HR Dashboard:**
- `POST /hr_login` — HR authentication (SHA-256 hashed passwords)
- `GET /hr_dashboard` — View all students with their submission counts, passed tests, and last submission time
- `POST /schedule_interview/<student_id>` — Schedule interview (date, time, location) and send email notification
- `POST /mark_selected/<student_id>` — Mark candidate as selected and send congratulation email

### Sandbox Runner (`sandbox_runner.py`)

Code execution is isolated using **Docker containers** for security:

- Student code is written to a temporary file
- A `python:3.9-slim` Docker container is spun up with the code mounted as a volume
- Input is passed via stdin; output and errors are captured
- Execution has a 5-second timeout to prevent infinite loops
- The container is automatically removed after execution (`--rm` flag)

### Dockerfile (`Dockerfile.sandbox`)

Minimal image based on `python:3.9-slim` with a non-root `sandboxuser` for additional security.

### Coding Questions (10 total, 3 randomly selected per exam)

| # | Title | Description |
|---|---|---|
| 1 | Prime Check | Determine if a number is prime |
| 2 | Sum of List | Sum comma-separated numbers |
| 3 | Mean of List | Calculate mean (2 decimal places) |
| 4 | Median of List | Find the median value |
| 5 | Mode of List | Find the most frequent number |
| 6 | Standard Deviation | Population std dev (2 decimal places) |
| 7 | Count Missing Values | Count "NA" entries in a list |
| 8 | Linear Regression Prediction | Apply y = 2x + 3 |
| 9 | Word Count | Count words in a sentence |
| 10 | Unique Values | Count distinct values in a list |

Each question has 2 test cases with predefined input/expected output pairs, evaluated by exact string comparison.

### Templates (HTML)

- `login.html` — Unified login page for both students (passkey) and HR (username/password)
- `student_identify.html` — Name and email collection
- `student_exam.html` — Code editor with run/submit buttons, timer, and test result display
- `hr_dashboard.html` — Student overview table with schedule interview and mark selected actions
- `finish.html` — Exam completion confirmation
- `submitted.html` — Individual submission confirmation

### Auto-Seeding

On startup, `seed_initial_data()` automatically creates all database tables, generates 100 exam passkeys (PASS001–PASS100), inserts the default HR admin account (`admin` / `admin123`), and loads all 10 coding questions with their test cases.

---

## Database Schemas

### Behavioral Test Database (MySQL)

| Table | Purpose | Key Columns |
|---|---|---|
| `candidates` | Stores test-takers | candidate_id, name, email, submission_date |
| `questions` | Behavioral scenarios | question_id, scenario, status (active/inactive) |
| `options` | Answer choices per question | option_id, question_id, label (A/B/C/D), text, score |
| `answers` | Candidate responses | answer_id, candidate_id, question_id, option_id, score |
| `interpretations` | Score range meanings | interpretation_id, min_score, max_score, interpretation_text |
| `results` | Final scores and passkeys | result_id, candidate_id, total_score, interpretation_text, pass_key |
| `hr_users` | HR admin accounts | id, username, password (hashed) |

### Coding Exam Database (MySQL)

| Table | Purpose | Key Columns |
|---|---|---|
| `exam_passwords` | One-time passkeys | id, exam_password, is_used |
| `students` | Exam participants | id, name, email, exam_password_id, started_at |
| `questions` | Coding challenges | id, title, description, examples, tests (JSON) |
| `submissions` | Code submissions | id, student_id, question_id, language, submitted_code, status, passed_count, total_tests |
| `hr_users` | HR admin accounts | id, username, password, password_hash |

---

## Email Notification System

Emails are sent at three critical points in the pipeline, all using **Mailtrap SMTP** (a sandbox email testing service):

| Stage | Trigger | Content |
|---|---|---|
| ML Discovery | Top 5 candidates identified | Recruitment invitation for Data Analyst role |
| Behavioral Test — Pass | Score ≥ 40 | Congratulations + passkey + exam link + exam date |
| Behavioral Test — Fail | Score < 40 | Thank you + score + rejection notice |
| Coding Exam — Interview | HR schedules interview | Date, time, location details |
| Coding Exam — Selection | HR marks as selected | Congratulations + selection notice |

---

## Tech Stack

| Layer | Technology |
|---|---|
| Data Collection | Python, aiohttp, asyncio |
| ML / Data Science | scikit-learn (KMeans, Logistic Regression, StandardScaler), pandas, numpy |
| Model Serialization | pickle |
| Backend Frameworks | Flask, Flask-CORS |
| Database | MySQL (mysql-connector-python, SQLAlchemy + PyMySQL) |
| Authentication | passlib (PBKDF2-SHA256), hashlib (SHA-256), Flask sessions |
| Email | smtplib, Mailtrap SMTP |
| Code Sandbox | Docker (python:3.9-slim) |
| Frontend | HTML5, CSS3, Vanilla JavaScript |
| Environment Config | python-dotenv |

---

## Prerequisites

- Python 3.9+
- MySQL 8.0+
- Docker (for coding exam sandbox)
- Node.js / npm (not required, Python only)
- A Mailtrap account (for email testing)

---

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/<your-username>/hush-hush-recruiter.git
cd hush-hush-recruiter
```

### 2. ML Pipeline Setup

```bash
cd code/ML_model
pip install -r requirements.txt

# Run data collection (requires internet access to GitHub/StackOverflow APIs)
python github.py
python github_followers.py
python github_repos.py
python stackoverflow.py

# Run clustering (update file paths in Clusters.py first)
python Clusters.py

# Train the model
python train_test.py

# Run predictions on new data
python predictoin.py

# Send notification emails
python notification_service.py
```

### 3. Behavioral Test Portal Setup

```bash
cd code/behavioral_portal

# Install dependencies
pip install -r requirements.txt

# Set up the MySQL database
mysql -u root -p < data_schema/schema.sql

# Create a .env file (see Environment Variables section)

# Populate the database
cd behavioral_test_backend
python populate_db.py
python insert_interpretation.py

# Run the backend
python app.py
```

Open `behavioral_test_frontend/index.html` in a browser (or serve it via a simple HTTP server).

### 4. Coding Exam Portal Setup

```bash
cd coding-portal

# Install dependencies
pip install -r requirement.txt.txt

# Build the sandbox Docker image
docker build -f Dockerfile.sandbox -t python:3.9-slim .

# Create a .env file (see Environment Variables section)

# Run the application (auto-seeds the database on first run)
python app.py
```

---

## Environment Variables

### Behavioral Test Portal (`.env`)

```env
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=behavioral_test
EMAIL_ADDRESS=hr@example.com
EMAIL_PASSWORD=your_email_password
PASSING_SCORE=40
```

### Coding Exam Portal (`.env`)

```env
DB_URL=mysql+pymysql://root:your_password@localhost/coding_exam
EXAM_DURATION_MIN=60
FLASK_SECRET_KEY=your-secret-key
MAIL_SERVER=sandbox.smtp.mailtrap.io
MAIL_PORT=2525
MAIL_USERNAME=your_mailtrap_username
MAIL_PASSWORD=your_mailtrap_password
MAIL_DEFAULT_SENDER_NAME=HR Team
MAIL_DEFAULT_SENDER_EMAIL=hr@example.com
```

---

## Project Structure

```
hush-hush-recruiter/
│
├── README.md
├── .gitignore
├── hushHushRecruiter.pdf              # Project requirements document
│
├── code/
│   ├── ML_model/
│   │   ├── data_source.py             # Abstract base class for data sources
│   │   ├── github.py                  # GitHub user profile collector
│   │   ├── github_followers.py        # GitHub follower/repo count collector
│   │   ├── github_repos.py            # GitHub repository metadata collector
│   │   ├── stackoverflow.py           # StackOverflow user data collector
│   │   ├── Clusters.py                # KMeans clustering pipeline
│   │   ├── train_test.py              # Logistic Regression training
│   │   ├── predictoin.py              # Prediction on new data + top-5 selection
│   │   ├── notification_service.py    # Email sender for shortlisted candidates
│   │   ├── model.pkl                  # Serialized model + scaler
│   │   ├── requirements.txt           # Python dependencies
│   │   ├── README.md
│   │   ├── github_data_set/           # Intermediate and processed CSVs
│   │   │   ├── githubData.csv
│   │   │   ├── followers_url.csv
│   │   │   ├── repo_data.csv
│   │   │   ├── final_merged_data.csv
│   │   │   ├── final_transform2(in).csv
│   │   │   ├── Clustered_data_.csv
│   │   │   └── Clustered_data_for_classfication.csv
│   │   ├── Stackoverflow_data_set/
│   │   │   ├── stackoverflow_data.csv
│   │   │   └── stackoverflow_data_Cleaned_data.csv
│   │   └── new_dataset_test/          # Test data for prediction
│   │       ├── new_repo_data.csv
│   │       ├── followers_url.csv
│   │       ├── new_data_with_consistent_emails.csv
│   │       └── new_data_cluster.csv
│   │
│   └── behavioral_portal/
│       ├── requirements.txt
│       ├── behavioral_test_backend/
│       │   ├── app.py                 # Flask REST API
│       │   ├── config.py              # DB config loader
│       │   ├── questions.json         # 10 behavioral scenarios
│       │   ├── interpretations.json   # Score range interpretations
│       │   ├── populate_db.py         # Seed questions into MySQL
│       │   ├── insert_interpretation.py # Seed interpretations
│       │   └── import_data.py         # Combined data importer
│       ├── behavioral_test_frontend/
│       │   ├── index.html             # Single-page test interface
│       │   ├── script.js              # Timer, navigation, API calls
│       │   └── style.css              # Styling
│       └── data_schema/
│           └── schema.sql             # MySQL table definitions + seed data
│
├── coding-portal/
│   ├── app.py                         # Flask app with SQLAlchemy
│   ├── sandbox_runner.py              # Docker-based code executor
│   ├── Dockerfile.sandbox             # Minimal Python sandbox image
│   ├── requirement.txt.txt            # Python dependencies
│   └── templates/
│       ├── login.html                 # Student + HR login
│       ├── student_identify.html      # Name/email collection
│       ├── student_exam.html          # Code editor + timer
│       ├── finish.html                # Exam completion
│       ├── submitted.html             # Submission confirmation
│       ├── hr_login.html              # HR-specific login
│       ├── hr_dashboard.html          # Student results + actions
│       ├── home.html                  # Landing page
│       ├── index.html                 # Alternative entry
│       └── student_details.html       # Student info view
│
└── presentation/
    ├── README.md
    ├── Hush Hush Recruiter.pptx       # Main presentation deck
    ├── presentation1/
    │   └── Hush Hush Recruiter.pptx
    ├── presentation2/
    │   └── Arch Design.drawio.pdf     # Architecture design diagram
    └── presentation3/
        └── README.md
```

---

## How It All Connects

The three modules form a sequential funnel:

**Step 1:** The ML pipeline runs independently to discover developer talent. It scrapes GitHub and StackOverflow, clusters developers by activity metrics, classifies new profiles, and emails the top 5 candidates with a recruitment invitation.

**Step 2:** Invited candidates click through to the behavioral test portal, where they complete a timed scenario-based assessment. The system auto-scores their responses, generates an interpretation, and — if they pass — creates a unique passkey (like `PASS060`) and emails it to them along with the coding exam link and schedule.

**Step 3:** Candidates use their one-time passkey to log into the coding exam portal. They solve 3 randomly selected programming problems within the time limit. Their code runs in isolated Docker containers for security. HR reviewers then use the dashboard to evaluate results, schedule interviews, and send final selection notifications.

Every transition between modules is mediated by email: the ML pipeline emails candidates to start the behavioral test, the behavioral test emails passkeys to start the coding exam, and the coding portal emails interview schedules and selection results to finalize the hiring process.
