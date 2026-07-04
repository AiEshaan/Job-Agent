"""
agents/resume_parser.py
-----------------------
AI-powered resume parser that extracts structured data from resume text.
Uses the LLM to parse skills, experience, education, projects, and contact info.
"""

import json
from llm import get_router


def parse_resume(resume_text: str) -> dict:
    """
    Parse resume text into structured profile data using AI.
    
    Returns dict with keys:
        name, email, phone, location, linkedin, github,
        summary, skills, experience, education, projects,
        target_roles, target_locations
    """
    if not resume_text or len(resume_text.strip()) < 50:
        return _empty_profile()

    system = (
        "You are an expert resume parser. Extract ALL structured data from the resume. "
        "Return ONLY valid JSON. Be thorough. Extract every skill, every job, every project. "
        "For dates, keep the original format from the resume. "
        "For bullets, extract each bullet point as a separate string. "
        "If a field is not found, use an empty string or empty list."
    )

    prompt = f"""Parse this resume into structured JSON.

RESUME TEXT:
{resume_text[:6000]}

Return EXACTLY this JSON structure:
{{
    "name": "Full Name",
    "email": "email@example.com",
    "phone": "+1-xxx-xxx-xxxx",
    "location": "City, State/Country",
    "linkedin": "https://linkedin.com/in/...",
    "github": "https://github.com/...",
    "summary": "2-3 sentence professional summary",
    "skills": ["Skill 1", "Skill 2", ...],
    "target_roles": ["Job Title 1", "Job Title 2"],
    "target_locations": ["City 1", "Remote"],
    "experience": [
        {{
            "company": "Company Name",
            "title": "Job Title",
            "start": "YYYY-MM or Mon YYYY",
            "end": "YYYY-MM or Present",
            "bullets": ["Achievement 1", "Achievement 2"]
        }}
    ],
    "education": [
        {{
            "school": "University Name",
            "degree": "Degree and Major",
            "year": "YYYY or YYYY-YYYY"
        }}
    ],
    "projects": [
        {{
            "name": "Project Name",
            "description": "One line description",
            "link": "https://..."
        }}
    ]
}}

Rules:
- Extract skills from both the skills section AND from experience bullets
- For target_roles: infer likely job titles from the experience and skills
- For target_locations: use the location from the resume header
- For experience bullets: keep the original bullet text, don't summarize
- For projects: only include if explicitly mentioned in the resume
- Phone numbers: keep original format
- If linkedin/github not found, use empty string"""

    try:
        router = get_router()
        result = router.route("resume", prompt, system=system)
        parsed = _parse_json(result)
        return _clean_profile(parsed)
    except Exception as e:
        print(f"Resume parsing failed: {e}")
        return _empty_profile()


def _parse_json(text: str) -> dict:
    """Extract JSON from LLM response (handles thinking/reasoning models)."""
    import re

    # Try direct parse first
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        pass

    # Try extracting from markdown code block
    json_match = re.search(r'```(?:json)?\s*\n?(.*?)\n?```', text, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group(1).strip())
        except json.JSONDecodeError:
            pass

    # Find the FIRST complete JSON object in the response
    # (skip thinking/reasoning text that precedes the JSON)
    depth = 0
    start = -1
    for i, ch in enumerate(text):
        if ch == '{':
            if depth == 0:
                start = i
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0 and start >= 0:
                try:
                    return json.loads(text[start:i + 1])
                except json.JSONDecodeError:
                    start = -1
                    continue

    raise ValueError(f"Could not parse JSON from response: {text[:300]}")


def _clean_profile(data: dict) -> dict:
    """Clean and validate the parsed profile data."""
    profile = _empty_profile()

    # Simple fields
    for field in ["name", "email", "phone", "location", "linkedin", "github", "summary"]:
        val = data.get(field, "")
        profile[field] = str(val).strip() if val else ""

    # List fields
    for field in ["skills", "target_roles", "target_locations"]:
        val = data.get(field, [])
        profile[field] = [str(s).strip() for s in val if s and str(s).strip()] if isinstance(val, list) else []

    # Experience
    for exp in data.get("experience", []):
        if not isinstance(exp, dict):
            continue
        profile["experience"].append({
            "company": str(exp.get("company", "")).strip(),
            "title": str(exp.get("title", "")).strip(),
            "start": str(exp.get("start", "")).strip(),
            "end": str(exp.get("end", "")).strip(),
            "bullets": [str(b).strip() for b in exp.get("bullets", []) if b and str(b).strip()],
        })

    # Education
    for edu in data.get("education", []):
        if not isinstance(edu, dict):
            continue
        profile["education"].append({
            "school": str(edu.get("school", "")).strip(),
            "degree": str(edu.get("degree", "")).strip(),
            "year": str(edu.get("year", "")).strip(),
        })

    # Projects
    for proj in data.get("projects", []):
        if not isinstance(proj, dict):
            continue
        profile["projects"].append({
            "name": str(proj.get("name", "")).strip(),
            "description": str(proj.get("description", "")).strip(),
            "link": str(proj.get("link", "")).strip(),
        })

    return profile


def _empty_profile() -> dict:
    return {
        "name": "", "email": "", "phone": "", "location": "",
        "linkedin": "", "github": "", "summary": "",
        "skills": [], "target_roles": [], "target_locations": [],
        "experience": [], "education": [], "projects": [],
    }