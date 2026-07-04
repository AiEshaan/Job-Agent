"""
resume_selector.py
-------------------
Picks the best-fitting resume for a given job description out of
multiple resumes you maintain (SWE, PM, UI/UX, Web Dev, etc).

How it works:
1. Loads data/resumes.json, a manifest of {role, file, keywords}
2. Sends the job description + the list of available resume roles to
   the LLM, asks it to pick the single best match
3. Falls back sensibly if there's only one resume, or none configured
"""

import json
from pathlib import Path
from llm import ask_email_agent
from config import DATA_DIR, PROJECT_ROOT

RESUME_MANIFEST_PATH = DATA_DIR / "resumes.json"


def load_resume_manifest() -> list[dict]:
    """
    Returns a list like:
    [{"role": "Software Engineer", "file": "data/resumes/swe_resume.pdf", "keywords": [...]}, ...]
    Returns [] if no manifest exists yet.
    """
    if not RESUME_MANIFEST_PATH.exists():
        return []
    return json.loads(RESUME_MANIFEST_PATH.read_text())


def select_resume(job_title: str, job_description: str) -> dict | None:
    """
    Given a job title + description, returns the manifest entry
    (dict with 'role' and 'file') for the best-matching resume.
    Returns None if no resumes are configured.
    """
    resumes = load_resume_manifest()

    if not resumes:
        print("  No resumes configured in data/resumes.json - skipping resume selection.")
        return None

    if len(resumes) == 1:
        return resumes[0]

    options_text = "\n".join(
        f"{i+1}. {r['role']} - keywords: {', '.join(r.get('keywords', []))}"
        for i, r in enumerate(resumes)
    )

    system_prompt = """You match job descriptions to the single best-fitting resume category.
Reply with ONLY the number of the best match. No explanation, no other text."""

    prompt = f"""Job title: {job_title}

Job description (excerpt):
{job_description[:2000]}

Available resumes:
{options_text}

Which resume number is the best fit for this job? Reply with only the number."""

    try:
        reply = ask_email_agent(prompt, system=system_prompt, max_tokens=10).strip()
        digits = "".join(c for c in reply if c.isdigit())
        index = int(digits) - 1
        if 0 <= index < len(resumes):
            chosen = resumes[index]
            print(f"  Selected resume: {chosen['role']} ({chosen['file']})")
            return chosen
    except Exception as e:
        print(f"  Resume selection failed ({e}), falling back to keyword matching.")

    text = (job_title + " " + job_description).lower()
    best, best_score = None, -1
    for r in resumes:
        score = sum(1 for kw in r.get("keywords", []) if kw.lower() in text)
        if score > best_score:
            best, best_score = r, score

    if best:
        print(f"  Selected resume (keyword fallback): {best['role']} ({best['file']})")
    return best


def resolve_resume_path(entry: dict | None) -> str | None:
    """
    Turns a manifest entry into an absolute file path, checking it exists.
    Returns None if the file is missing.
    """
    if not entry:
        return None
    path = PROJECT_ROOT / entry["file"]
    if not path.exists():
        print(f"  Resume file not found: {path}")
        return None
    return str(path)


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 3:
        print('Usage: python resume_selector.py "Job Title" "Job description text..."')
        sys.exit(1)
    result = select_resume(sys.argv[1], sys.argv[2])
    print(result)
