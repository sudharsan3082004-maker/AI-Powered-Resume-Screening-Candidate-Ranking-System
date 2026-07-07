# AI-Powered Resume Screening & Candidate Ranking System

A premium, interactive web application built with **FastAPI**, **SQLite**, and modern **Vanilla JS/CSS** that automates candidate shortlisting and resume parsing using Natural Language Processing (NLP).

## 🚀 Features

- **Text Preprocessing & Parsing**: Cleans raw resume texts, tokenizes, removes English stopwords, and extracts contact info (Name, Email, Phone) using regular expression heuristics.
- **Skill Alignment Analysis**: Matches resumes against job requirements using a comprehensive predefined skill dictionary (Languages, Frameworks, Libraries, Cloud, Databases, Soft skills).
- **Match Scoring & Ranking**: Generates candidate scores using a weighted combination of explicit skills checklist matching (60%) and Cosine Similarity of preprocessed tokens (40%).
- **Interactive Dashboard**:
  - **Leaderboard**: Visualizes ranked candidates with color-coded score badges and progress bars.
  - **Details Drawer**: On clicking a candidate, slides open to show matched/missing skill tags, contact details, and a syntax-highlighted resume text viewer.
- **SQLite Database Inspector**: An interactive browser to explore raw database tables (`jobs`, `candidates`, `screenings`) and records directly in the UI.

---

## 🛠️ Tech Stack

- **Backend**: FastAPI, Uvicorn, SQLite (`sqlite3`), Pandas, NumPy, PyPDF
- **Frontend**: HTML5, Vanilla CSS (Glassmorphism, Dark mode, CSS custom variables, Outfit/Inter typography), Vanilla ES6 JavaScript (Fetch API, SPA view routing)

---

## 💻 Getting Started

### 1. Install Dependencies
```bash
pip install fastapi uvicorn pandas numpy pydantic python-multipart pypdf
```

### 2. Pre-populate Mock Data (Optional)
Run the verification script to initialize the SQLite database schema and load sample job postings and candidates:
```bash
python backend/test_setup.py
```

### 3. Start the Web Server
Launch the FastAPI uvicorn server:
```bash
python -m uvicorn backend.main:app --reload
```

Open your browser and navigate to **[http://127.0.0.1:8000/](http://127.0.0.1:8000/)** to interact with the system!

---

## 📂 Project Structure

```
├── backend/
│   ├── database.py       # SQLite database connection & CRUD helpers
│   ├── main.py           # FastAPI routing & API endpoints
│   ├── nlp_processor.py  # Cleaning, keyword matching & scoring algorithms
│   └── test_setup.py     # Schema creator & mock-data generator
├── frontend/
│   ├── index.html        # Main dashboard structure & layout
│   ├── style.css         # Glassmorphism dark-themed design system
│   └── app.js            # Client-side routing, uploaders, and state management
├── .gitignore
└── README.md
```
