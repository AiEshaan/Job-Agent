"""
agents/ats_scorer.py
--------------------
ATS Compatibility Scorer Agent.
Analyzes a resume against a job description and returns:
- ATS score (0-100)
- Missing keywords
- Keyword match details
- Improvement suggestions
"""

import json
import re
from typing import Optional

from config import RESUME_TRUNCATE_CHARS
from db import get_connection
from llm import get_router


def score_resume(job_description: str, resume_text: str, job_id: Optional[int] = None) -> dict:
    """
    Score a resume against a job description using AI.
    Returns structured ATS analysis.
    
    Args:
        job_description: Full job description text
        resume_text: Full resume text
        job_id: Optional job ID to store results in DB
    
    Returns:
        Dict with score, missing_keywords, keyword_match_details, suggestions
    """
    prompt = f"""You are an ATS (Applicant Tracking System) expert. Analyze this resume against the job description.

JOB DESCRIPTION:
{job_description[:3000]}

RESUME:
{resume_text[:RESUME_TRUNCATE_CHARS]}

Return ONLY valid JSON with this exact structure:
{{
    "score": <integer 0-100>,
    "missing_keywords": ["keyword1", "keyword2"],
    "keyword_match_details": {{
        "keyword": "present" or "absent"
    }},
    "suggestions": ["specific suggestion 1", "suggestion 2"]
}}"""

    system = "You are an expert ATS system. Analyze resumes and return structured JSON only. Be critical - a perfect score should be rare."

    try:
        result = get_router().route_structured("resume", prompt, system=system)
    except Exception as e:
        result = {
            "score": None,
            "missing_keywords": [],
            "keyword_match_details": {},
            "suggestions": [f"ATS analysis failed: {str(e)[:200]}"],
        }

    # Ensure required keys exist
    result.setdefault("missing_keywords", [])
    result.setdefault("keyword_match_details", {})
    result.setdefault("suggestions", [])

    # Clamp score
    if result.get("score") is not None:
        result["score"] = max(0, min(100, int(result["score"])))

    # Clamp score
    result["score"] = max(0, min(100, int(result["score"])))

    # Store in database if job_id provided
    if job_id:
        _store_ats_score(job_id, result)

    return result


def _store_ats_score(job_id: int, result: dict):
    """Store ATS score in the database."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO ats_scores (job_id, score, missing_keywords, suggestions, keyword_match_details)
            VALUES (?, ?, ?, ?, ?)
        """, (
            job_id,
            result["score"],
            json.dumps(result["missing_keywords"]),
            json.dumps(result["suggestions"]),
            json.dumps(result["keyword_match_details"]),
        ))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"  ⚠️  Could not store ATS score: {e}")


def extract_keywords(text: str) -> list[str]:
    """Extract important keywords from text (simple NLP-free approach)."""
    # Common tech keywords pattern
    tech_keywords = [
        "python", "javascript", "typescript", "react", "node", "sql", "aws",
        "docker", "kubernetes", "git", "api", "rest", "graphql", "mongodb",
        "postgresql", "redis", "fastapi", "django", "flask", "tensorflow",
        "pytorch", "machine learning", "deep learning", "nlp", "computer vision",
        "ci/cd", "terraform", "ansible", "linux", "agile", "scrum",
    ]
    text_lower = text.lower()
    found = [kw for kw in tech_keywords if kw in text_lower]
    return found


if __name__ == "__main__":
    # Quick test
    jd = "Looking for a Python developer with React experience and AWS knowledge."
    resume = "Experienced developer. Skills: Python, Java, Docker."
    result = score_resume(jd, resume)
    print(f"ATS Score: {result['score']}/100")
    print(f"Missing keywords: {result['missing_keywords']}")
    print(f"Suggestions: {result['suggestions']}")
