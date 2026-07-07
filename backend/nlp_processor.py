import re
import io
import math
from typing import Dict, List, Set, Tuple
import pypdf

# Predefined common skill keywords grouped by category
SKILL_KEYWORDS = {
    # Programming Languages
    "python": "Python",
    "javascript": "JavaScript",
    "typescript": "TypeScript",
    "java": "Java",
    "c++": "C++",
    "cpp": "C++",
    "c#": "C#",
    "csharp": "C#",
    "ruby": "Ruby",
    "php": "PHP",
    "go": "Go",
    "golang": "Go",
    "rust": "Rust",
    "swift": "Swift",
    "kotlin": "Kotlin",
    "sql": "SQL",
    "html": "HTML",
    "css": "CSS",
    
    # Data Science & ML / AI
    "pandas": "Pandas",
    "numpy": "NumPy",
    "scikit-learn": "Scikit-Learn",
    "sklearn": "Scikit-Learn",
    "tensorflow": "TensorFlow",
    "pytorch": "PyTorch",
    "keras": "Keras",
    "nlp": "Natural Language Processing (NLP)",
    "natural language processing": "Natural Language Processing (NLP)",
    "machine learning": "Machine Learning (ML)",
    "ml": "Machine Learning (ML)",
    "deep learning": "Deep Learning",
    "artificial intelligence": "Artificial Intelligence (AI)",
    "ai": "Artificial Intelligence (AI)",
    "computer vision": "Computer Vision",
    "data analysis": "Data Analysis",
    "data visualization": "Data Visualization",
    "matplotlib": "Matplotlib",
    "seaborn": "Seaborn",
    "scipy": "SciPy",
    
    # Frameworks & Libraries
    "fastapi": "FastAPI",
    "flask": "Flask",
    "django": "Django",
    "react": "React",
    "vue": "Vue",
    "angular": "Angular",
    "next.js": "Next.js",
    "nextjs": "Next.js",
    "node.js": "Node.js",
    "nodejs": "Node.js",
    "express": "Express.js",
    "spring boot": "Spring Boot",
    "spring": "Spring Boot",
    "laravel": "Laravel",
    
    # Databases & Cloud
    "sqlite": "SQLite",
    "postgresql": "PostgreSQL",
    "postgres": "PostgreSQL",
    "mysql": "MySQL",
    "mongodb": "MongoDB",
    "redis": "Redis",
    "aws": "Amazon Web Services (AWS)",
    "azure": "Microsoft Azure",
    "gcp": "Google Cloud Platform (GCP)",
    "docker": "Docker",
    "kubernetes": "Kubernetes",
    
    # Software Engineering & Methodology
    "git": "Git",
    "github": "GitHub",
    "ci/cd": "CI/CD",
    "agile": "Agile",
    "scrum": "Scrum",
    "oop": "Object-Oriented Programming (OOP)",
    "object-oriented programming": "Object-Oriented Programming (OOP)",
    "rest api": "REST API",
    "restful": "REST API",
    "microservices": "Microservices",
    "resume screening": "Resume Screening",
    "candidate ranking": "Candidate Ranking"
}

# Standard English stopwords (to clean texts)
STOPWORDS = {
    "i", "me", "my", "myself", "we", "our", "ours", "ourselves", "you", "your", "yours", "yourself", "yourselves",
    "he", "him", "his", "himself", "she", "her", "hers", "herself", "it", "its", "itself", "they", "them", "their",
    "theirs", "themselves", "what", "which", "who", "whom", "this", "that", "these", "those", "am", "is", "are",
    "was", "were", "be", "been", "being", "have", "has", "had", "having", "do", "does", "did", "doing", "a", "an",
    "the", "and", "but", "if", "or", "because", "as", "until", "while", "of", "at", "by", "for", "with", "about",
    "against", "between", "into", "through", "during", "before", "after", "above", "below", "to", "from", "up",
    "down", "in", "out", "on", "off", "over", "under", "again", "further", "then", "once", "here", "there", "when",
    "where", "why", "how", "all", "any", "both", "each", "few", "more", "most", "other", "some", "such", "no", "nor",
    "not", "only", "own", "same", "so", "than", "too", "very", "s", "t", "can", "will", "just", "don", "should", "now"
}

def clean_text(text: str) -> str:
    """Cleans text by lowercasing, removing special characters, and extra whitespace."""
    if not text:
        return ""
    text = text.lower()
    # Replace newlines/tabs with space
    text = re.sub(r'[\r\n\t]+', ' ', text)
    # Remove special chars but keep basic alphanumeric and spaces
    text = re.sub(r'[^a-z0-9\s\-\+\#\.\/]', '', text)
    # Remove extra spaces
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def tokenize(text: str) -> List[str]:
    """Tokenizes text and removes stopwords."""
    cleaned = clean_text(text)
    words = cleaned.split(' ')
    return [word for word in words if word and word not in STOPWORDS]

def parse_pdf(file_bytes: bytes) -> str:
    """Extracts text from PDF bytes using PyPDF."""
    text_content = []
    try:
        pdf_file = io.BytesIO(file_bytes)
        reader = pypdf.PdfReader(pdf_file)
        for page in reader.pages:
            text = page.extract_text()
            if text:
                text_content.append(text)
    except Exception as e:
        print(f"Error parsing PDF: {e}")
    return "\n".join(text_content)

def extract_contact_info(text: str) -> Tuple[str, str, str]:
    """Extracts candidate Name, Email, and Phone using heuristics/regexes."""
    # Find email
    email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', text)
    email = email_match.group(0) if email_match else ""
    
    # Find phone number (supports common formats)
    phone_match = re.search(r'(?:\+?\d{1,3}[\s-]?)?\(?\d{3}\)?[\s-]?\d{3}[\s-]?\d{4}', text)
    phone = phone_match.group(0) if phone_match else ""
    
    # Simple Name extraction heuristic: First line that isn't empty, if it's short
    name = "Unknown Candidate"
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    for line in lines[:3]:
        # If line contains letters and is 2-4 words, assume it's the name
        words = line.split()
        if 1 < len(words) <= 4 and all(w.isalpha() or '-' in w for w in words):
            name = line
            break
            
    return name, email, phone

def extract_skills(text: str) -> List[str]:
    """Extracts technical and soft skills from text using pre-defined dictionary."""
    cleaned = clean_text(text)
    extracted = set()
    
    # 1. Check exact matches for multi-word or compound skills first
    for key, formal_name in SKILL_KEYWORDS.items():
        # Check boundary matching to prevent partial matches like 'go' in 'google'
        # Escaping special characters like ++ and #
        pattern = r'\b' + re.escape(key) + r'\b'
        # Special check for keys that contain symbols like C++, C#
        if '++' in key or '#' in key:
            pattern = re.escape(key)
        
        if re.search(pattern, cleaned):
            extracted.add(formal_name)
            
    return sorted(list(extracted))

def compute_cosine_similarity(text1: str, text2: str) -> float:
    """Computes a simple term frequency cosine similarity between two texts."""
    tokens1 = tokenize(text1)
    tokens2 = tokenize(text2)
    
    if not tokens1 or not tokens2:
        return 0.0
        
    # Get combined vocabulary
    vocab = set(tokens1 + tokens2)
    
    # Create word frequency dictionaries
    freq1 = {}
    freq2 = {}
    for word in tokens1:
        freq1[word] = freq1.get(word, 0) + 1
    for word in tokens2:
        freq2[word] = freq2.get(word, 0) + 1
        
    # Compute dot product and magnitudes
    dot_product = 0.0
    mag1 = 0.0
    mag2 = 0.0
    
    for word in vocab:
        val1 = freq1.get(word, 0)
        val2 = freq2.get(word, 0)
        dot_product += val1 * val2
        mag1 += val1 ** 2
        mag2 += val2 ** 2
        
    if mag1 == 0 or mag2 == 0:
        return 0.0
        
    return dot_product / (math.sqrt(mag1) * math.sqrt(mag2))

def match_candidate_to_job(resume_text: str, job_description: str) -> Dict:
    """Matches a resume to a job description, computing scores and extracting skills."""
    resume_skills = extract_skills(resume_text)
    job_skills = extract_skills(job_description)
    
    resume_skills_set = set(resume_skills)
    job_skills_set = set(job_skills)
    
    # Calculate matching and missing skills
    matching_skills = sorted(list(resume_skills_set.intersection(job_skills_set)))
    missing_skills = sorted(list(job_skills_set.difference(resume_skills_set)))
    
    # 1. Skill Match Score (percentage of JD skills present in Resume)
    if len(job_skills_set) > 0:
        skill_score = len(matching_skills) / len(job_skills_set)
    else:
        # If JD has no explicit skills, score based on simple overlap
        skill_score = 0.0 if not resume_skills_set else 0.5
        
    # 2. Semantic/Keyword Similarity (Cosine Similarity of preprocessed tokens)
    sim_score = compute_cosine_similarity(resume_text, job_description)
    
    # 3. Overall Weighted Score
    # Give higher weight to skills alignment (60%) and keyword overlap (40%)
    overall_score = (0.6 * skill_score) + (0.4 * sim_score)
    overall_score_percentage = round(overall_score * 100, 1)
    
    return {
        "overall_score": overall_score_percentage,
        "skill_score": round(skill_score * 100, 1),
        "similarity_score": round(sim_score * 100, 1),
        "matching_skills": matching_skills,
        "missing_skills": missing_skills,
        "extracted_skills": resume_skills
    }
