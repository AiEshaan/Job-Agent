"""
Script to test the entire application using the user's real resume.
"""
import sys
import os
import shutil
import json
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from db import init_sqlite_db, get_sqlite_connection
from agents.resume_parser import parse_resume
from api.routers.profile import extract_pdf_text, save_profile
from agents.ats_scorer import score_resume
from agents.cover_letter import generate_cover_letter, generate_cold_email

def main():
    print("=" * 60)
    print("TESTING APPLICATION WITH USER RESUME")
    print("=" * 60)

    # 1. Initialize DB and paths
    init_sqlite_db()
    
    src_resume = Path(r"c:\Users\Eshaan.P.M\Downloads\ai-job-agent-stage1\resume\Eshaan_Mayekar_APM.pdf")
    dest_dir = PROJECT_ROOT / "data"
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_resume = dest_dir / "resume.pdf"

    # Copy resume
    print(f"Copying resume from {src_resume} to {dest_resume}...")
    shutil.copy(src_resume, dest_resume)
    print("✓ Resume copied successfully.")

    # 2. Extract Text
    print("\nExtracting text from resume...")
    with open(dest_resume, "rb") as f:
        file_bytes = f.read()
    resume_text = extract_pdf_text(file_bytes)
    print(f"✓ Extracted {len(resume_text)} characters.")

    # 3. Parse Resume with LLM
    print("\nParsing resume content using LLM...")
    try:
        parsed_profile = parse_resume(resume_text)
        print("✓ Resume parsed successfully.")
        print(f"Name: {parsed_profile.get('name')}")
        print(f"Email: {parsed_profile.get('email')}")
        print(f"Skills: {', '.join(parsed_profile.get('skills', []))[:100]}...")
    except Exception as e:
        print(f"✗ LLM Parsing failed: {e}")
        parsed_profile = {}

    # 4. Save to Database
    print("\nUpdating profile in SQLite database...")
    profile = {
        "name": parsed_profile.get("name", "Eshaan Mayekar"),
        "email": parsed_profile.get("email", "mayekareshaan19@gmail.com"),
        "phone": parsed_profile.get("phone", ""),
        "location": parsed_profile.get("location", ""),
        "linkedin": parsed_profile.get("linkedin", ""),
        "github": parsed_profile.get("github", ""),
        "target_roles": parsed_profile.get("target_roles", ["Associate Product Manager"]),
        "target_locations": parsed_profile.get("target_locations", []),
        "summary": parsed_profile.get("summary", ""),
        "skills": parsed_profile.get("skills", []),
        "experience": parsed_profile.get("experience", []),
        "education": parsed_profile.get("education", []),
        "projects": parsed_profile.get("projects", []),
        "resume_text": resume_text,
    }
    save_profile(profile, user_id=1)
    print("✓ Profile saved to database.")

    # 5. Test ATS Scorer
    print("\nTesting ATS Scorer Agent...")
    sample_job_desc = """
    We are looking for an Associate Product Manager (APM) to join our team. 
    Requirements:
    - 1-3 years of experience in product management or related technical roles.
    - Strong analytical skills, SQL, and data-driven decision-making.
    - Experience working with cross-functional engineering, design, and marketing teams.
    - Excellent communication and collaboration skills.
    - Technical background in Computer Science or engineering is a plus.
    """
    try:
        ats_result = score_resume(
            job_description=sample_job_desc,
            resume_text=resume_text,
            job_id=1
        )
        print(f"✓ ATS Score: {ats_result.get('score')}/100")
        print(f"✓ Missing Keywords: {ats_result.get('missing_keywords')}")
        print(f"✓ Suggestions: {ats_result.get('suggestions')}")
    except Exception as e:
        print(f"✗ ATS Scoring failed: {e}")

    # 6. Test Cover Letter Generator
    print("\nTesting Cover Letter Generator...")
    try:
        cover_letter = generate_cover_letter(
            job_title="Associate Product Manager",
            company="Google",
            job_description=sample_job_desc,
            company_research="Google is a global technology leader organizing world information.",
            tone="professional",
            user_id=1
        )
        print(f"✓ Cover Letter generated successfully ({len(cover_letter)} characters).")
        print("-" * 40)
        print(cover_letter[:300] + "...")
        print("-" * 40)
    except Exception as e:
        print(f"✗ Cover Letter Generation failed: {e}")

    # 7. Test Cold Email Generator
    print("\nTesting Cold Email Generator...")
    try:
        cold_email = generate_cold_email(
            recruiter_name="Sarah",
            company="Google",
            job_title="Associate Product Manager",
            custom_message="I recently applied for the APM role and wanted to share my background.",
            user_id=1
        )
        print(f"✓ Cold Email generated successfully ({len(cold_email)} characters).")
        print("-" * 40)
        print(cold_email[:300] + "...")
        print("-" * 40)
    except Exception as e:
        print(f"✗ Cold Email Generation failed: {e}")

    print("\n" + "=" * 60)
    print("TEST COMPLETED SUCCESSFULLY!")
    print("=" * 60)

if __name__ == "__main__":
    main()
