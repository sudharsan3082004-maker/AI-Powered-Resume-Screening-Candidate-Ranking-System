from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Optional
import os
import uvicorn

from backend.nlp_processor import parse_pdf, extract_contact_info, extract_skills, match_candidate_to_job
from backend import database

# Define Pydantic Models for requests
class JobCreate(BaseModel):
    title: str
    description: str

class TextResumeScreen(BaseModel):
    resume_text: str
    candidate_name: Optional[str] = None
    candidate_email: Optional[str] = None
    candidate_phone: Optional[str] = None

app = FastAPI(title="Resume Screening & Candidate Ranking API")

# Enable CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup_event():
    # Initialize the database schema
    database.init_db()

# --- Job Endpoints ---

@app.post("/api/jobs")
def create_job(job: JobCreate):
    if not job.title.strip() or not job.description.strip():
        raise HTTPException(status_code=400, detail="Title and description cannot be empty")
    
    # Extract skills required based on the JD text
    skills_required = extract_skills(job.description)
    job_id = database.add_job(job.title, job.description, skills_required)
    
    return {"job_id": job_id, "title": job.title, "skills_required": skills_required}

@app.get("/api/jobs")
def get_jobs_list():
    return database.get_jobs()

@app.get("/api/jobs/{job_id}")
def get_job_detail(job_id: int):
    job = database.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job

@app.delete("/api/jobs/{job_id}")
def delete_job_entry(job_id: int):
    database.delete_job(job_id)
    return {"status": "success", "message": f"Job {job_id} deleted"}

# --- Resume Screening Endpoints ---

@app.post("/api/jobs/{job_id}/screen-text")
def screen_text_resume(job_id: int, request: TextResumeScreen):
    # Verify job exists
    job = database.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
        
    resume_text = request.resume_text
    if not resume_text.strip():
        raise HTTPException(status_code=400, detail="Resume text cannot be empty")
        
    # Extract contact info automatically if not provided
    name, email, phone = extract_contact_info(resume_text)
    if request.candidate_name:
        name = request.candidate_name
    if request.candidate_email:
        email = request.candidate_email
    if request.candidate_phone:
        phone = request.candidate_phone
        
    # Extract skills and match
    match_result = match_candidate_to_job(resume_text, job["description"])
    
    # Save candidate to DB
    candidate_id = database.add_candidate(
        name=name,
        email=email,
        phone=phone,
        raw_text=resume_text,
        extracted_skills=match_result["extracted_skills"]
    )
    
    # Save screening record
    screening_id = database.add_screening(
        job_id=job_id,
        candidate_id=candidate_id,
        match_score=match_result["overall_score"],
        matching_skills=match_result["matching_skills"],
        missing_skills=match_result["missing_skills"]
    )
    
    return {
        "screening_id": screening_id,
        "candidate_id": candidate_id,
        "name": name,
        "match_score": match_result["overall_score"],
        "match_details": match_result
    }

@app.post("/api/jobs/{job_id}/screen-file")
async def screen_file_resume(job_id: int, file: UploadFile = File(...)):
    # Verify job exists
    job = database.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
        
    # Read file content
    contents = await file.read()
    filename = file.filename.lower()
    
    resume_text = ""
    if filename.endswith(".pdf"):
        resume_text = parse_pdf(contents)
    elif filename.endswith(".txt"):
        try:
            resume_text = contents.decode("utf-8")
        except UnicodeDecodeError:
            try:
                resume_text = contents.decode("latin-1")
            except Exception:
                raise HTTPException(status_code=400, detail="Failed to decode text file")
    else:
        raise HTTPException(status_code=400, detail="Unsupported file format. Please upload PDF or TXT.")
        
    if not resume_text.strip():
        raise HTTPException(status_code=400, detail="Uploaded file is empty or contains no parseable text")
        
    # Extract contact info and name
    name, email, phone = extract_contact_info(resume_text)
    
    # Heuristic: If name extraction failed or returned default, use filename (cleaned up)
    if name == "Unknown Candidate":
        base_name = os.path.splitext(file.filename)[0]
        # Clean up separators
        name = base_name.replace("_", " ").replace("-", " ").title()
        
    # Match and score
    match_result = match_candidate_to_job(resume_text, job["description"])
    
    # Save to database
    candidate_id = database.add_candidate(
        name=name,
        email=email,
        phone=phone,
        raw_text=resume_text,
        extracted_skills=match_result["extracted_skills"]
    )
    
    screening_id = database.add_screening(
        job_id=job_id,
        candidate_id=candidate_id,
        match_score=match_result["overall_score"],
        matching_skills=match_result["matching_skills"],
        missing_skills=match_result["missing_skills"]
    )
    
    return {
        "screening_id": screening_id,
        "candidate_id": candidate_id,
        "name": name,
        "match_score": match_result["overall_score"],
        "match_details": match_result
    }

@app.get("/api/jobs/{job_id}/rankings")
def get_job_rankings(job_id: int):
    # Verify job exists
    job = database.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
        
    return database.get_screenings_for_job(job_id)

@app.get("/api/candidates/{candidate_id}")
def get_candidate(candidate_id: int):
    candidate = database.get_candidate_details(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return candidate

# --- SQLite Inspector Endpoints ---

@app.get("/api/database/schema")
def get_database_schema():
    return database.get_db_schema()

@app.get("/api/database/tables/{table_name}")
def get_database_table(table_name: str, limit: Optional[int] = 50):
    try:
        return database.get_table_data(table_name, limit)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

# Mount static files (Frontend dashboard)
# Make sure frontend folder exists
frontend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
os.makedirs(frontend_path, exist_ok=True)

app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")

if __name__ == "__main__":
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)
