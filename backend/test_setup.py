import sys
import os

# Add parent directory to path so we can run from parent or backend dir
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend import database
from backend.nlp_processor import match_candidate_to_job, extract_contact_info

def populate_mock_data():
    print("Initializing Database...")
    database.init_db()
    
    # 1. Check if jobs already exist, if so skip inserting mocks to avoid clutter
    existing_jobs = database.get_jobs()
    if len(existing_jobs) > 0:
        print("Database already contains data. Skipping mock insert.")
        return True
        
    print("Creating Mock Job Description...")
    jd_text = """
    We are looking for a Senior AI Developer.
    Required Skills:
    - Excellent Python programming skills.
    - Strong experience in Data Analysis using Pandas and NumPy.
    - Relational databases, specifically SQLite or PostgreSQL.
    - Solid understanding of NLP (Natural Language Processing) and Machine Learning techniques.
    - Familiarity with building APIs using FastAPI or Flask.
    """
    
    job_skills = ["Python", "Pandas", "NumPy", "SQLite", "Natural Language Processing (NLP)", "Machine Learning (ML)", "FastAPI", "Flask"]
    job_id = database.add_job(
        title="AI-Powered System Developer (Senior)",
        description=jd_text,
        skills_required=job_skills
    )
    print(f"Mock Job Created with ID: {job_id}")
    
    # 2. Mock Candidates
    candidates_data = [
        {
            "name": "Alice Vance",
            "email": "alice.vance@example.com",
            "phone": "+1 555-123-4567",
            "text": """
            Alice Vance
            Email: alice.vance@example.com | Phone: 555-123-4567
            
            SUMMARY:
            Experienced Data Scientist and AI Engineer.
            
            TECHNICAL SKILLS:
            - Languages: Python, SQL, JavaScript
            - Data Science: Pandas, NumPy, Scikit-learn
            - Database: SQLite, PostgreSQL
            - AI/NLP: Natural Language Processing, BERT, TF-IDF
            - Web: FastAPI, Git
            
            EXPERIENCE:
            Developed an AI-powered Resume Screening & Candidate Ranking System using Python, Pandas, NumPy, SQLite, and NLP.
            Automated candidate shortlisting by matching resumes with job descriptions using keyword-based analysis.
            """
        },
        {
            "name": "Bob Miller",
            "email": "bob.miller@webdev.co",
            "phone": "+1 (555) 987-6543",
            "text": """
            Bob Miller - Web Developer
            bob.miller@webdev.co | 555-987-6543
            
            SKILLS:
            Python, JavaScript, Django, Flask, HTML, CSS, Git, Docker, PostgreSQL, SQL.
            
            EXPERIENCE:
            Full Stack Web Developer with 3 years of experience. Built REST APIs using Flask and managed databases with PostgreSQL.
            """
        },
        {
            "name": "Charlie Stone",
            "email": "charlie@stone.io",
            "phone": "555-456-7890",
            "text": """
            Charlie Stone
            charlie@stone.io | 555-456-7890
            
            PROFESSIONAL SKILLS:
            Java, Spring Boot, Spring, C++, Hibernate, Kubernetes, AWS, Microservices.
            
            EXPERIENCE:
            Enterprise systems engineer focusing on cloud deployment and microservices in Java.
            """
        }
    ]
    
    print("Matching Candidates & Inserting Rankings...")
    for cand in candidates_data:
        # Match against JD
        match = match_candidate_to_job(cand["text"], jd_text)
        
        # Insert Candidate
        cand_id = database.add_candidate(
            name=cand["name"],
            email=cand["email"],
            phone=cand["phone"],
            raw_text=cand["text"],
            extracted_skills=match["extracted_skills"]
        )
        
        # Insert Screening
        database.add_screening(
            job_id=job_id,
            candidate_id=cand_id,
            match_score=match["overall_score"],
            matching_skills=match["matching_skills"],
            missing_skills=match["missing_skills"]
        )
        print(f"Screened {cand['name']}: Score = {match['overall_score']}%")
        
    print("\nVerifying Leaderboard Rankings:")
    rankings = database.get_screenings_for_job(job_id)
    for idx, r in enumerate(rankings):
        print(f"Rank {idx+1}: {r['candidate_name']} - Score: {r['match_score']}% (Matched: {len(r['matching_skills'])} / Missing: {len(r['missing_skills'])})")
        
    print("\nDatabase initialization complete and verified successfully!")
    return True

if __name__ == "__main__":
    populate_mock_data()
