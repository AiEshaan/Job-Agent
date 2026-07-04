"""
api/routers/profile.py
-----------------------
Profile CRUD endpoints + resume upload with AI parsing.
Stored in SQLite, with JSON file fallback for CLI backward compatibility.
"""

import json
import os
from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File
from api.schemas.profile import ProfileResponse, ProfileUpdate
from config import PROFILE_PATH, DATA_DIR
from agents.resume_parser import parse_resume
from db import get_sqlite_connection
from api.dependencies import verify_auth

router = APIRouter(prefix="/profile", tags=["profile"])

RESUME_PATH = DATA_DIR / "resume.pdf"


def _profile_from_row(row) -> dict:
    profile = dict(row)
    profile.pop("id", None)
    profile.pop("created_at", None)
    profile.pop("updated_at", None)
    for field in ("target_roles", "target_locations", "skills", "experience", "education", "projects"):
        if isinstance(profile.get(field), str):
            profile[field] = json.loads(profile[field])
    return profile


def _migrate_from_json(user_id: int):
    """Migrate profile from JSON file to SQLite if DB is empty."""
    conn = get_sqlite_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM user_profiles WHERE user_id = ?", (user_id,))
    if cursor.fetchone():
        return False
    try:
        with open(PROFILE_PATH) as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return False
    for field in ("target_roles", "target_locations", "skills", "experience", "education", "projects"):
        if field in data and not isinstance(data[field], str):
            data[field] = json.dumps(data[field])
    cursor.execute(
        """INSERT INTO user_profiles (user_id, name, email, phone, location, linkedin, github,
           target_roles, target_locations, summary, skills, experience, education, projects, resume_text)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            user_id,
            data.get("name", ""),
            data.get("email", ""),
            data.get("phone", ""),
            data.get("location", ""),
            data.get("linkedin", ""),
            data.get("github", ""),
            data.get("target_roles", "[]"),
            data.get("target_locations", "[]"),
            data.get("summary", ""),
            data.get("skills", "[]"),
            data.get("experience", "[]"),
            data.get("education", "[]"),
            data.get("projects", "[]"),
            data.get("resume_text", ""),
        ),
    )
    conn.commit()
    return True


def load_profile(user_id: int = 1) -> dict:
    conn = get_sqlite_connection()
    cursor = conn.cursor()
    _migrate_from_json(user_id)
    cursor.execute("SELECT * FROM user_profiles WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return {}
    return _profile_from_row(row)


def save_profile(data: dict, user_id: int = 1):
    conn = get_sqlite_connection()
    cursor = conn.cursor()
    db_data = dict(data)
    for field in ("target_roles", "target_locations", "skills", "experience", "education", "projects"):
        if field in db_data and not isinstance(db_data[field], str):
            db_data[field] = json.dumps(db_data[field])
    cursor.execute(
        """INSERT INTO user_profiles (user_id, name, email, phone, location, linkedin, github,
           target_roles, target_locations, summary, skills, experience, education, projects, resume_text)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(user_id) DO UPDATE SET
           name=excluded.name, email=excluded.email, phone=excluded.phone, location=excluded.location,
           linkedin=excluded.linkedin, github=excluded.github,
           target_roles=excluded.target_roles, target_locations=excluded.target_locations,
           summary=excluded.summary, skills=excluded.skills, experience=excluded.experience,
           education=excluded.education, projects=excluded.projects, resume_text=excluded.resume_text,
           updated_at=CURRENT_TIMESTAMP""",
        (
            user_id,
            db_data.get("name", ""),
            db_data.get("email", ""),
            db_data.get("phone", ""),
            db_data.get("location", ""),
            db_data.get("linkedin", ""),
            db_data.get("github", ""),
            db_data.get("target_roles", "[]"),
            db_data.get("target_locations", "[]"),
            db_data.get("summary", ""),
            db_data.get("skills", "[]"),
            db_data.get("experience", "[]"),
            db_data.get("education", "[]"),
            db_data.get("projects", "[]"),
            db_data.get("resume_text", ""),
        ),
    )
    conn.commit()
    conn.close()

    PROFILE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(PROFILE_PATH, "w") as f:
        json.dump(data, f, indent=2)


def extract_pdf_text(file_bytes: bytes) -> str:
    from pypdf import PdfReader
    import io
    reader = PdfReader(io.BytesIO(file_bytes))
    text_parts = []
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text_parts.append(page_text)
    return "\n\n".join(text_parts)


def extract_docx_text(file_bytes: bytes) -> str:
    from docx import Document
    import io
    doc = Document(io.BytesIO(file_bytes))
    text_parts = []
    for para in doc.paragraphs:
        if para.text.strip():
            text_parts.append(para.text.strip())
    return "\n\n".join(text_parts)


def extract_text(file_bytes: bytes, filename: str) -> str:
    ext = filename.lower().rsplit(".", 1)[-1]
    if ext == "pdf":
        return extract_pdf_text(file_bytes)
    elif ext == "docx":
        return extract_docx_text(file_bytes)
    else:
        raise HTTPException(status_code=400, detail="Unsupported format. Use PDF or DOCX.")


@router.get("", response_model=ProfileResponse)
def get_profile(request: Request, _auth=Depends(verify_auth)):
    user_id = request.state.user["id"]
    profile = load_profile(user_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    profile["has_resume_file"] = RESUME_PATH.exists() or (DATA_DIR / "resume.docx").exists()
    return profile


@router.put("", response_model=ProfileResponse)
def update_profile(request: Request, updates: ProfileUpdate, _auth=Depends(verify_auth)):
    user_id = request.state.user["id"]
    profile = load_profile(user_id)
    update_data = updates.model_dump(exclude_unset=True)
    profile.update(update_data)
    save_profile(profile, user_id)
    profile["has_resume_file"] = RESUME_PATH.exists() or (DATA_DIR / "resume.docx").exists()
    return profile


@router.post("/init", response_model=ProfileResponse)
def init_profile(request: Request, _auth=Depends(verify_auth)):
    user_id = request.state.user["id"]
    template = {
        "name": "", "email": "", "phone": "", "location": "",
        "linkedin": "", "github": "", "target_roles": [],
        "target_locations": [], "summary": "", "skills": [],
        "experience": [], "education": [], "projects": [],
        "resume_text": "",
    }
    save_profile(template, user_id)
    template["has_resume_file"] = False
    return template


@router.post("/resume")
async def upload_resume(request: Request, file: UploadFile = File(...), _auth=Depends(verify_auth)):
    user_id = request.state.user["id"]
    ext = file.filename.lower().rsplit(".", 1)[-1]
    if ext not in ("pdf", "docx"):
        raise HTTPException(status_code=400, detail="Only PDF and DOCX files are supported")

    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large (max 10MB)")

    try:
        resume_text = extract_text(content, file.filename)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to extract text: {str(e)}")

    if len(resume_text.strip()) < 50:
        raise HTTPException(status_code=400, detail="Could not extract enough text from the file. Make sure it's not scanned/image-only.")

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    save_path = DATA_DIR / f"resume.{ext}"
    with open(save_path, "wb") as f:
        f.write(content)

    profile = load_profile(user_id)
    profile["resume_text"] = resume_text
    save_profile(profile, user_id)

    parsed = {}
    try:
        parsed = parse_resume(resume_text)
    except Exception as e:
        print(f"Resume AI parsing failed (text saved): {e}")

    if parsed:
        if parsed.get("name"):           profile["name"] = parsed["name"]
        if parsed.get("email"):          profile["email"] = parsed["email"]
        if parsed.get("phone"):          profile["phone"] = parsed["phone"]
        if parsed.get("location"):       profile["location"] = parsed["location"]
        if parsed.get("linkedin"):       profile["linkedin"] = parsed["linkedin"]
        if parsed.get("github"):         profile["github"] = parsed["github"]
        if parsed.get("summary"):        profile["summary"] = parsed["summary"]
        if parsed.get("skills"):         profile["skills"] = parsed["skills"]
        if parsed.get("target_roles"):   profile["target_roles"] = parsed["target_roles"]
        if parsed.get("target_locations"): profile["target_locations"] = parsed["target_locations"]
        if parsed.get("experience"):     profile["experience"] = parsed["experience"]
        if parsed.get("education"):      profile["education"] = parsed["education"]
        if parsed.get("projects"):       profile["projects"] = parsed["projects"]
        save_profile(profile, user_id)

    return {
        "filename": file.filename,
        "size": len(content),
        "resume_text": resume_text,
        "parsed": parsed,
        "auto_filled": bool(parsed),
        "fields_filled": [k for k, v in parsed.items() if isinstance(v, str) and v] +
                         [k for k, v in parsed.items() if isinstance(v, list) and v],
        "message": "Resume uploaded, text extracted, and profile auto-filled" if parsed else "Resume text saved. AI parsing failed — you can fill in fields manually.",
    }


@router.get("/resume")
def get_resume_status(request: Request, _auth=Depends(verify_auth)):
    user_id = request.state.user["id"]
    profile = load_profile(user_id)
    pdf_exists = RESUME_PATH.exists()
    docx_exists = (DATA_DIR / "resume.docx").exists()
    return {
        "uploaded": pdf_exists or docx_exists,
        "has_text": bool(profile.get("resume_text")),
        "filename": "resume.pdf" if pdf_exists else "resume.docx" if docx_exists else None,
        "text_length": len(profile.get("resume_text", "")),
        "auto_filled": bool(profile.get("name")) or bool(profile.get("skills")),
    }
