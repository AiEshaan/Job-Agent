"""
comprehensive_agent_test.py
---------------------------
End-to-end tests for all AI Job Agent modules.
Tests each agent independently via direct function calls and API.
"""

import sys
import json
import time
import signal
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# ── helpers ──────────────────────────────────────────────────
PASS = 0
FAIL = 0
SKIP = 0
RESULTS = []

def section(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")

def ok(name, detail=""):
    global PASS
    PASS += 1
    RESULTS.append(("PASS", name, detail))
    print(f"  ✅ {name}" + (f" — {detail}" if detail else ""))

def fail(name, detail=""):
    global FAIL
    FAIL += 1
    RESULTS.append(("FAIL", name, detail))
    print(f"  ❌ {name} — {detail}")

def skip(name, detail=""):
    global SKIP
    SKIP += 1
    RESULTS.append(("SKIP", name, detail))
    print(f"  ⏭️  {name} — {detail}")

def with_timeout(fn, timeout_sec=60):
    """Run fn() with a timeout. Returns (result, None) or (None, error_msg)."""
    import concurrent.futures
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(fn)
        try:
            result = future.result(timeout=timeout_sec)
            return result, None
        except concurrent.futures.TimeoutError:
            return None, f"Timed out after {timeout_sec}s"
        except Exception as e:
            return None, str(e)


# ═══════════════════════════════════════════════════════════════
# 1.  AUTH + PROFILE SETUP
# ═══════════════════════════════════════════════════════════════
section("AUTH & PROFILE SETUP")

import os
os.environ["REQUIRE_AUTH"] = "false"   # allow unauthenticated calls for unit tests

from api.auth import create_token, pwd_context
from config import DB_PATH
import sqlite3

# Ensure test user exists
conn = sqlite3.connect(DB_PATH, check_same_thread=False)
conn.row_factory = sqlite3.Row
conn.execute("PRAGMA foreign_keys = ON")
conn.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        is_verified INTEGER DEFAULT 0,
        verification_token TEXT,
        openrouter_api_key TEXT DEFAULT '',
        gmail_address TEXT DEFAULT '',
        gmail_app_password TEXT DEFAULT '',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
""")
existing = conn.execute("SELECT id FROM users WHERE email = ?", ("test@test.com",)).fetchone()
hashed = pwd_context.hash("TestPass123")
if existing:
    conn.execute("UPDATE users SET password_hash = ? WHERE email = ?", (hashed, "test@test.com"))
else:
    conn.execute(
        "INSERT INTO users (email, password_hash, is_verified, gmail_address) VALUES (?, ?, ?, ?)",
        ("test@test.com", hashed, 1, "test@test.com"),
    )
conn.commit()
row = conn.execute("SELECT id FROM users WHERE email = ?", ("test@test.com",)).fetchone()
user_id = row["id"]
conn.close()
ok("Test user ready", f"user_id={user_id}")

# Setup profile
from utils import load_profile
from db import get_connection

conn = get_connection()
conn.execute("""
    CREATE TABLE IF NOT EXISTS user_profiles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        name TEXT DEFAULT '',
        email TEXT DEFAULT '',
        phone TEXT DEFAULT '',
        location TEXT DEFAULT '',
        linkedin TEXT DEFAULT '',
        github TEXT DEFAULT '',
        target_roles TEXT DEFAULT '[]',
        target_locations TEXT DEFAULT '[]',
        summary TEXT DEFAULT '',
        skills TEXT DEFAULT '[]',
        experience TEXT DEFAULT '[]',
        education TEXT DEFAULT '[]',
        projects TEXT DEFAULT '[]',
        resume_text TEXT DEFAULT '',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
""")
conn.execute("""
    INSERT OR REPLACE INTO user_profiles (user_id, name, email, location, summary, skills, target_roles)
    VALUES (?, ?, ?, ?, ?, ?, ?)
""", (
    user_id, "Eshaan P M", "eshaan@example.com", "Bangalore, India",
    "Full-stack developer with 3 years of experience in Python, React, and cloud infrastructure.",
    json.dumps(["Python", "React", "TypeScript", "AWS", "Docker", "PostgreSQL", "FastAPI", "Machine Learning"]),
    json.dumps(["Software Engineer", "Full Stack Developer", "ML Engineer"]),
))
conn.commit()
conn.close()
ok("Profile seeded", "name=Eshaan P M, skills=8")


# ═══════════════════════════════════════════════════════════════
# 2.  RESUME PARSER
# ═══════════════════════════════════════════════════════════════
section("RESUME PARSER")

try:
    from resume_selector import select_resume, resolve_resume_path, load_resume_manifest
    manifest = load_resume_manifest()
    if manifest:
        ok("Resume manifest loaded", f"{len(manifest)} resumes")
    else:
        skip("Resume manifest empty", "No data/resumes.json found — add resumes to test")
except Exception as e:
    fail("Resume manifest load", str(e))

# Test resume text extraction from PDF
try:
    from api.routers.profile import extract_pdf_text, extract_docx_text, extract_text
    ok("PDF/DOCX extractors importable")
except Exception as e:
    fail("Resume extractor import", str(e))


# ═══════════════════════════════════════════════════════════════
# 3.  JOB SCRAPING AGENT  (direct)
# ═══════════════════════════════════════════════════════════════
section("JOB SCRAPING AGENT")

try:
    from job_scraper import scrape_greenhouse_jobs, scrape_lever_jobs, scrape_ashby_jobs, scrape_smartrecruiters_jobs

    # Greenhouse — try a known company
    try:
        jobs = scrape_greenhouse_jobs("gitlab")
        if jobs:
            ok("Greenhouse scrape", f"found {len(jobs)} jobs for gitlab — first: {jobs[0].get('title')}")
        else:
            skip("Greenhouse scrape", "No jobs returned (may be network/rate limit)")
    except Exception as e:
        fail("Greenhouse scrape", str(e))

    # Lever
    try:
        jobs = scrape_lever_jobs("gitlab")
        if jobs:
            ok("Lever scrape", f"found {len(jobs)} jobs for gitlab")
        else:
            skip("Lever scrape", "No jobs returned")
    except Exception as e:
        fail("Lever scrape", str(e))

    # Ashby
    try:
        jobs = scrape_ashby_jobs("vercel")
        if jobs:
            ok("Ashby scrape", f"found {len(jobs)} jobs for vercel")
        else:
            skip("Ashby scrape", "No jobs returned")
    except Exception as e:
        fail("Ashby scrape", str(e))

    # SmartRecruiters
    try:
        jobs = scrape_smartrecruiters_jobs("spotify")
        if jobs:
            ok("SmartRecruiters scrape", f"found {len(jobs)} jobs for spotify")
        else:
            skip("SmartRecruiters scrape", "No jobs returned")
    except Exception as e:
        fail("SmartRecruiters scrape", str(e))

except Exception as e:
    fail("Job scraper import", str(e))


# ═══════════════════════════════════════════════════════════════
# 4.  ATS SCORING AGENT
# ═══════════════════════════════════════════════════════════════
section("ATS SCORING AGENT")

try:
    from agents.ats_scorer import score_resume, extract_keywords

    # Keyword extraction (no LLM needed)
    kw = extract_keywords("Looking for a Python developer with React and AWS experience")
    ok("Keyword extraction", f"found: {kw}")

    # Full ATS scoring (requires LLM)
    jd = "We are looking for a Senior Software Engineer with 5+ years of experience in Python, React, AWS, Docker, and Kubernetes. Must have strong communication skills and experience with CI/CD pipelines."
    resume_text = "Eshaan P M — Full-stack developer. Skills: Python, React, TypeScript, AWS, Docker, PostgreSQL, FastAPI, Machine Learning. 3 years experience building web apps and data pipelines."
    try:
        result, err = with_timeout(lambda: score_resume(jd, resume_text), timeout_sec=90)
        if err:
            fail("ATS scoring (LLM)", err)
        elif result:
            score = result.get("score")
            missing = result.get("missing_keywords", [])
            suggestions = result.get("suggestions", [])
            ok("ATS scoring", f"score={score}/100, missing={missing[:3]}, suggestions={len(suggestions)}")
        else:
            fail("ATS scoring (LLM)", "No result")
    except Exception as e:
        fail("ATS scoring (LLM)", str(e))

except Exception as e:
    fail("ATS scorer import", str(e))


# ═══════════════════════════════════════════════════════════════
# 5.  COVER LETTER GENERATION AGENT
# ═══════════════════════════════════════════════════════════════
section("COVER LETTER GENERATION AGENT")

try:
    from agents.cover_letter import generate_cover_letter, generate_cold_email

    # Cover letter (requires LLM)
    try:
        letter, err = with_timeout(lambda: generate_cover_letter(
            "Software Engineer",
            "Google",
            "Building the future of search. Need Python, Go, distributed systems.",
            user_id=user_id,
        ), timeout_sec=90)
        if err:
            fail("Cover letter generation (LLM)", err)
        elif letter and len(letter) > 50:
            ok("Cover letter generation", f"length={len(letter)} chars — starts: {letter[:80]}...")
        else:
            fail("Cover letter generation", "Response too short or empty")
    except Exception as e:
        fail("Cover letter generation (LLM)", str(e))

    # Cold email via cover_letter module
    try:
        email, err = with_timeout(lambda: generate_cold_email("John Smith", "Google", "Software Engineer", user_id=user_id), timeout_sec=90)
        if err:
            fail("Cold email (cover_letter, LLM)", err)
        elif email and len(email) > 30:
            ok("Cold email (cover_letter)", f"length={len(email)} chars")
        else:
            fail("Cold email (cover_letter)", "Response too short or empty")
    except Exception as e:
        fail("Cold email (cover_letter, LLM)", str(e))

except Exception as e:
    fail("Cover letter import", str(e))


# ═══════════════════════════════════════════════════════════════
# 6.  COLD EMAIL AGENT (email_drafter)
# ═══════════════════════════════════════════════════════════════
section("COLD EMAIL AGENT (email_drafter)")

try:
    from email_drafter import draft_cold_email, draft_follow_up_email

    # Draft cold email
    try:
        result, err = with_timeout(lambda: draft_cold_email("Sarah Johnson", "Google", "Engineering Manager", user_id=user_id), timeout_sec=90)
        if err:
            fail("Cold email draft (LLM)", err)
        elif isinstance(result, dict) and "subject" in result and "body" in result:
            ok("Cold email draft", f"subject='{result['subject'][:50]}', body_len={len(result['body'])}")
        else:
            fail("Cold email draft", f"Expected dict with subject/body, got: {type(result)}")
    except Exception as e:
        fail("Cold email draft (LLM)", str(e))

    # Draft follow-up
    try:
        followup, err = with_timeout(lambda: draft_follow_up_email("Sarah Johnson", "Exploring opportunities at Google", 7), timeout_sec=90)
        if err:
            fail("Follow-up email draft (LLM)", err)
        elif followup and len(followup) > 30:
            ok("Follow-up email draft", f"length={len(followup)} chars")
        else:
            fail("Follow-up email draft", "Response too short")
    except Exception as e:
        fail("Follow-up email draft (LLM)", str(e))

except Exception as e:
    fail("Cold email agent import", str(e))


# ═══════════════════════════════════════════════════════════════
# 7.  FOLLOW-UP AGENT WORKFLOW (LangGraph)
# ═══════════════════════════════════════════════════════════════
section("FOLLOW-UP AGENT WORKFLOW")

try:
    from agents.runner import run_follow_up, list_runs, get_run_status

    # Run follow-up agent (finds stale applications, drafts follow-ups)
    try:
        result, err = with_timeout(lambda: run_follow_up(days_threshold=30, user_id=user_id), timeout_sec=90)
        if err:
            fail("Follow-up agent run", err)
        elif isinstance(result, dict):
            status = result.get("status", "unknown")
            drafts = result.get("drafts", [])
            ok("Follow-up agent run", f"status={status}, drafts={len(drafts)}")
        else:
            fail("Follow-up agent run", f"Unexpected result type: {type(result)}")
    except Exception as e:
        fail("Follow-up agent run", str(e))

    # List runs
    try:
        runs = list_runs()
        ok("List agent runs", f"found {len(runs)} runs")
    except Exception as e:
        fail("List agent runs", str(e))

except Exception as e:
    fail("Follow-up agent import", str(e))


# ═══════════════════════════════════════════════════════════════
# 8.  RECRUITER FINDER AGENT
# ═══════════════════════════════════════════════════════════════
section("RECRUITER FINDER AGENT")

try:
    from agents.recruiter_finder import find_recruiters

    try:
        recruiters = find_recruiters("Google", "google.com")
        if isinstance(recruiters, list):
            ok("Recruiter finder", f"found {len(recruiters)} recruiters")
            if recruiters:
                r = recruiters[0]
                ok("First recruiter", f"name={r.get('name')}, email={r.get('email')}, source={r.get('source')}")
        else:
            fail("Recruiter finder", f"Expected list, got: {type(recruiters)}")
    except Exception as e:
        fail("Recruiter finder", str(e))

except Exception as e:
    fail("Recruiter finder import", str(e))


# ═══════════════════════════════════════════════════════════════
# 9.  COLD EMAIL GRAPH (LangGraph)
# ═══════════════════════════════════════════════════════════════
section("COLD EMAIL GRAPH (LangGraph)")

try:
    from agents.runner import run_cold_email

    try:
        result, err = with_timeout(lambda: run_cold_email(
            "John Smith", "Google", "google.com",
            "Software Engineer", "I'm very interested in this role",
            user_id=user_id,
            contact_email="john@google.com",
        ), timeout_sec=90)
        if err:
            fail("Cold email graph", err)
        elif isinstance(result, dict):
            status = result.get("status", "unknown")
            ok("Cold email graph", f"status={status}")
        else:
            fail("Cold email graph", f"Unexpected: {type(result)}")
    except Exception as e:
        fail("Cold email graph", str(e))

except Exception as e:
    fail("Cold email graph import", str(e))


# ═══════════════════════════════════════════════════════════════
# 10.  AUTO-APPLY GRAPH (LangGraph)
# ═══════════════════════════════════════════════════════════════
section("AUTO-APPLY GRAPH (LangGraph)")

try:
    from agents.runner import run_auto_apply

    try:
        result, err = with_timeout(lambda: run_auto_apply(min_fit_score=0.9, user_id=user_id), timeout_sec=90)
        if err:
            fail("Auto-apply graph", err)
        elif isinstance(result, dict):
            status = result.get("status", "unknown")
            ok("Auto-apply graph", f"status={status}")
        else:
            fail("Auto-apply graph", f"Unexpected: {type(result)}")
    except Exception as e:
        fail("Auto-apply graph", str(e))

except Exception as e:
    fail("Auto-apply graph import", str(e))


# ═══════════════════════════════════════════════════════════════
# 11.  JOB DISCOVERY GRAPH (LangGraph)
# ═══════════════════════════════════════════════════════════════
section("JOB DISCOVERY GRAPH (LangGraph)")

try:
    from agents.runner import run_job_discovery

    try:
        result, err = with_timeout(lambda: run_job_discovery(["gitlab"], ["greenhouse"], user_id=user_id), timeout_sec=90)
        if err:
            fail("Job discovery graph", err)
        elif isinstance(result, dict):
            jobs_found = result.get("jobs_found", 0)
            ok("Job discovery graph", f"jobs_found={jobs_found}")
        else:
            fail("Job discovery graph", f"Unexpected: {type(result)}")
    except Exception as e:
        fail("Job discovery graph", str(e))

except Exception as e:
    fail("Job discovery graph import", str(e))


# ═══════════════════════════════════════════════════════════════
# 12.  LLM ROUTER
# ═══════════════════════════════════════════════════════════════
section("LLM ROUTER")

try:
    from llm import get_router, ModelRouter

    router = get_router()
    ok("Router singleton", f"type={type(router).__name__}")

    # Test a simple prompt
    try:
        response, err = with_timeout(lambda: router.route("email", "Say 'hello world' and nothing else.", max_tokens=20), timeout_sec=60)
        if err:
            fail("LLM route (email)", err)
        elif response and "hello" in response.lower():
            ok("LLM route (email)", f"response: {response[:50]}")
        else:
            fail("LLM route (email)", f"Unexpected: {response[:80] if response else 'None'}")
    except Exception as e:
        fail("LLM route (email)", str(e))

    # Test structured
    try:
        result, err = with_timeout(lambda: router.route_structured("email", 'Return {"status": "ok", "count": 5}', system="Return only JSON"), timeout_sec=60)
        if err:
            fail("LLM route_structured", err)
        elif isinstance(result, dict) and result.get("status") == "ok":
            ok("LLM route_structured", f"result={result}")
        else:
            fail("LLM route_structured", f"Unexpected: {result}")
    except Exception as e:
        fail("LLM route_structured", str(e))

except Exception as e:
    fail("LLM router import", str(e))


# ═══════════════════════════════════════════════════════════════
# SUMMARY
# ═══════════════════════════════════════════════════════════════
print(f"\n{'='*60}")
print(f"  FINAL RESULTS")
print(f"{'='*60}")
print(f"  ✅ Passed:  {PASS}")
print(f"  ❌ Failed:  {FAIL}")
print(f"  ⏭️  Skipped: {SKIP}")
print(f"  Total:     {PASS + FAIL + SKIP}")
print(f"{'='*60}")

if FAIL > 0:
    print("\n  FAILURES:")
    for status, name, detail in RESULTS:
        if status == "FAIL":
            print(f"    • {name}: {detail}")

sys.exit(1 if FAIL > 0 else 0)
