import sqlite3
import json
import os
from typing import List, Dict, Tuple, Any

DB_PATH = os.path.join(os.path.dirname(__file__), "resume_screener.db")

def get_connection():
    """Returns a SQLite connection with row factory enabled."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initializes the SQLite database with required tables."""
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # 1. Create Jobs table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                skills_required TEXT
            )
        """)
        
        # 2. Create Candidates table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS candidates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT,
                phone TEXT,
                raw_text TEXT NOT NULL,
                extracted_skills TEXT
            )
        """)
        
        # 3. Create Screenings table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS screenings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id INTEGER NOT NULL,
                candidate_id INTEGER NOT NULL,
                match_score REAL NOT NULL,
                matching_skills TEXT,
                missing_skills TEXT,
                screening_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(job_id) REFERENCES jobs(id) ON DELETE CASCADE,
                FOREIGN KEY(candidate_id) REFERENCES candidates(id) ON DELETE CASCADE
            )
        """)
        
        conn.commit()

# --- Job Operations ---

def add_job(title: str, description: str, skills_required: List[str]) -> int:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO jobs (title, description, skills_required) VALUES (?, ?, ?)",
            (title, description, json.dumps(skills_required))
        )
        conn.commit()
        return cursor.lastrowid

def get_jobs() -> List[Dict[str, Any]]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM jobs ORDER BY id DESC")
        rows = cursor.fetchall()
        
        result = []
        for r in rows:
            row_dict = dict(r)
            row_dict["skills_required"] = json.loads(row_dict["skills_required"]) if row_dict["skills_required"] else []
            result.append(row_dict)
        return result

def get_job(job_id: int) -> Dict[str, Any]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
        row = cursor.fetchone()
        if not row:
            return None
        row_dict = dict(row)
        row_dict["skills_required"] = json.loads(row_dict["skills_required"]) if row_dict["skills_required"] else []
        return row_dict

def delete_job(job_id: int):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
        conn.commit()

# --- Candidate & Screening Operations ---

def add_candidate(name: str, email: str, phone: str, raw_text: str, extracted_skills: List[str]) -> int:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO candidates (name, email, phone, raw_text, extracted_skills) VALUES (?, ?, ?, ?, ?)",
            (name, email, phone, raw_text, json.dumps(extracted_skills))
        )
        conn.commit()
        return cursor.lastrowid

def add_screening(job_id: int, candidate_id: int, match_score: float, matching_skills: List[str], missing_skills: List[str]) -> int:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO screenings (job_id, candidate_id, match_score, matching_skills, missing_skills) VALUES (?, ?, ?, ?, ?)",
            (job_id, candidate_id, match_score, json.dumps(matching_skills), json.dumps(missing_skills))
        )
        conn.commit()
        return cursor.lastrowid

def get_screenings_for_job(job_id: int) -> List[Dict[str, Any]]:
    """Gets candidate rankings and screening scores for a specific job."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                s.id as screening_id,
                s.match_score,
                s.matching_skills,
                s.missing_skills,
                s.screening_date,
                c.id as candidate_id,
                c.name as candidate_name,
                c.email as candidate_email,
                c.phone as candidate_phone,
                c.extracted_skills as candidate_skills,
                c.raw_text as candidate_raw_text
            FROM screenings s
            JOIN candidates c ON s.candidate_id = c.id
            WHERE s.job_id = ?
            ORDER BY s.match_score DESC
        """, (job_id,))
        rows = cursor.fetchall()
        
        result = []
        for r in rows:
            row_dict = dict(r)
            row_dict["matching_skills"] = json.loads(row_dict["matching_skills"]) if row_dict["matching_skills"] else []
            row_dict["missing_skills"] = json.loads(row_dict["missing_skills"]) if row_dict["missing_skills"] else []
            row_dict["candidate_skills"] = json.loads(row_dict["candidate_skills"]) if row_dict["candidate_skills"] else []
            result.append(row_dict)
        return result

def get_candidate_details(candidate_id: int) -> Dict[str, Any]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM candidates WHERE id = ?", (candidate_id,))
        row = cursor.fetchone()
        if not row:
            return None
        row_dict = dict(row)
        row_dict["extracted_skills"] = json.loads(row_dict["extracted_skills"]) if row_dict["extracted_skills"] else []
        return row_dict

# --- SQLite Inspector Operations ---

def get_db_schema() -> Dict[str, List[Dict[str, Any]]]:
    """Gets all tables and their columns/types from the SQLite DB."""
    schema = {}
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
        tables = [row["name"] for row in cursor.fetchall()]
        
        for table in tables:
            cursor.execute(f"PRAGMA table_info({table})")
            columns = [{"name": col["name"], "type": col["type"]} for col in cursor.fetchall()]
            schema[table] = columns
            
    return schema

def get_table_data(table_name: str, limit: int = 50) -> Dict[str, Any]:
    """Retrieves all rows and columns for a table to inspect it in the UI."""
    with get_connection() as conn:
        cursor = conn.cursor()
        # Verify table name safely against valid DB tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name = ?", (table_name,))
        if not cursor.fetchone():
            raise ValueError("Invalid table name")
            
        cursor.execute(f"SELECT * FROM {table_name} LIMIT ?", (limit,))
        rows = cursor.fetchall()
        
        if not rows:
            # Table is empty, fetch columns only
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns = [col["name"] for col in cursor.fetchall()]
            return {"columns": columns, "rows": []}
            
        columns = list(rows[0].keys())
        data_rows = [dict(row) for row in rows]
        return {"columns": columns, "rows": data_rows}
