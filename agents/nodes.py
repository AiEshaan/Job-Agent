"""
agents/nodes.py
---------------
Node functions for LangGraph agent graphs.
Each node wraps existing CLI functionality.
"""

import json
from datetime import datetime
from typing import Optional

from db import get_connection
from utils import load_profile


def scrape_next_company(state: dict) -> dict:
    from job_scraper import scrape_company
    idx = state["current_index"]
    if idx >= len(state["companies"]):
        return {**state, "completed": True}

    company = state["companies"][idx]
    try:
        jobs = scrape_company(company, state.get("platforms"))
        state["jobs_found"].extend(jobs)
        print(f"  Found {len(jobs)} jobs for {company}")
    except Exception as e:
        state["errors"].append(f"Failed to scrape {company}: {e}")

    state["current_index"] = idx + 1
    return state


def decide_next_company(state: dict) -> str:
    if state["current_index"] >= len(state["companies"]):
        return "done"
    return "continue"


# ============================================================
# Cold Email Nodes
# ============================================================
def find_email_address(state: dict) -> dict:
    from email_finder import find_email, domain_search
    name_parts = state["contact_name"].strip().split()
    first_name = name_parts[0] if name_parts else ""
    last_name = name_parts[-1] if len(name_parts) > 1 else ""
    result = find_email(state["domain"], first_name, last_name)
    if result:
        state["contact_email"] = result["email"]
        state["email_found"] = True
    else:
        emails = domain_search(state["domain"])
        if emails:
            state["contact_email"] = emails[0]["email"]
            state["email_found"] = True
        else:
            state["email_found"] = False
            state["error"] = "No email found"
    return state


def verify_email_address(state: dict) -> dict:
    """Verify the found email is deliverable before proceeding."""
    from email_finder import verify_email
    if not state.get("contact_email"):
        state["email_verified"] = False
        return state
    result = verify_email(state["contact_email"])
    status = result.get("status", "unknown")
    state["email_verified"] = status in ("deliverable", "unknown")
    if status == "undeliverable":
        state["error"] = f"Email {state['contact_email']} is undeliverable"
    return state


def check_duplicate(state: dict) -> dict:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT COUNT(*) FROM emails_sent es
        JOIN contacts c ON es.contact_id = c.id
        WHERE c.email = ?
    """, (state["contact_email"],))
    count = cursor.fetchone()[0]
    conn.close()
    state["already_emailed"] = count > 0
    return state


def draft_email(state: dict) -> dict:
    from email_drafter import draft_cold_email
    user_id = state.get("user_id", 1)
    result = draft_cold_email(
        state["contact_name"],
        state["company"],
        state.get("title"),
        state.get("custom_message"),
        user_id,
    )
    state["draft_body"] = result["body"]
    state["draft_subject"] = result["subject"]
    return state


def record_and_send(state: dict) -> dict:
    from email_sender import send_email
    from db import get_connection

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO contacts (name, email, company, title, source) VALUES (?, ?, ?, ?, ?)",
        (state["contact_name"], state["contact_email"],
         state["company"], state.get("title"), "agent"),
    )
    conn.commit()
    contact_id = cursor.lastrowid

    sent = send_email(state["contact_email"], state["draft_subject"], state["draft_body"])
    if sent:
        cursor.execute(
            "INSERT INTO emails_sent (contact_id, subject, body, status) VALUES (?, ?, ?, 'sent')",
            (contact_id, state["draft_subject"], state["draft_body"]),
        )
        conn.commit()
        state["sent"] = True
    else:
        state["error"] = "Failed to send email"
    conn.close()
    return state


# ============================================================
# Auto-Apply Nodes
# ============================================================
def fetch_high_fit_jobs(state: dict) -> dict:
    from job_scraper import get_high_fit_jobs, calculate_fit_score
    from utils import load_profile
    jobs = get_high_fit_jobs(state["min_fit_score"])
    if not jobs:
        # Try to calculate fit scores for existing jobs
        user_id = state.get("user_id", 1)
        profile = load_profile(user_id)
        if profile:
            from db import get_connection
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id, title, company, url, description FROM jobs WHERE fit_score IS NULL OR fit_score = 0")
            unscored = cursor.fetchall()
            conn.close()
            for row in unscored:
                job = {'id': row[0], 'title': row[1], 'company': row[2], 'url': row[3], 'description': row[4] or ''}
                score = calculate_fit_score(job, profile)
                if score is not None and score >= state["min_fit_score"]:
                    jobs.append({**job, 'fit_score': score})
            if not jobs and unscored:
                # Return all unscored jobs if none meet threshold
                for row in unscored:
                    jobs.append({'id': row[0], 'title': row[1], 'company': row[2], 'url': row[3], 'description': row[4] or '', 'fit_score': 0.5})
    state["high_fit_jobs"] = jobs
    state["current_index"] = 0
    return state


def generate_cover_letter(state: dict) -> dict:
    from llm import ask_email_agent
    jobs = state.get("high_fit_jobs", [])
    idx = state.get("current_job_index", 0)

    if not jobs or idx >= len(jobs):
        state["cover_letter"] = ""
        return state

    job = jobs[idx]
    user_id = state.get("user_id", 1)
    profile = load_profile(user_id)
    resume_text = profile.get("resume_text", "")[:2000]
    job_desc = job.get("description", "")[:2000]

    prompt = f"""Write a personalized cover letter for this job application.

Job: {job.get('title')} at {job.get('company')}
{('Job Description:\n' + job_desc) if job_desc else '(No job description available — write based on title and company only)'}

Candidate: {profile.get('name', 'the applicant')}
Skills: {', '.join(profile.get('skills', [])[:15])}
{('Resume excerpt:\n' + resume_text) if resume_text else ''}

Write a compelling, non-template cover letter that connects the candidate's specific experience to this role. Keep it under 300 words."""
    letter = ask_email_agent(prompt)
    state["cover_letter"] = letter
    return state


def apply_to_next_job(state: dict) -> dict:
    import asyncio
    import os
    from config import AUTO_APPLY_DRY_RUN
    from db import get_sqlite_connection

    idx = state["current_job_index"]
    if idx >= len(state["high_fit_jobs"]):
        state["completed"] = True
        return state

    job = state["high_fit_jobs"][idx]
    dry_run = AUTO_APPLY_DRY_RUN

    try:
        if dry_run:
            result = {"success": True, "message": f"[DRY RUN] Would apply to {job.get('title')} at {job.get('company')}"}
        else:
            from auto_applier import apply_to_jobs_sync
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                loop = None
            if loop and loop.is_running():
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as pool:
                    future = pool.submit(apply_to_jobs_sync, [job["url"]], True)
                    raw = future.result(timeout=120)
            else:
                raw = apply_to_jobs_sync([job["url"]], headless=True)
            result = raw[0] if raw else {"success": False, "message": "No result"}

        state["results"].append(result)

        if result.get("success") and not dry_run:
            try:
                conn = get_sqlite_connection()
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO applications (job_id, status, notes) VALUES (?, 'submitted', ?)",
                    (job["id"], f"Auto-applied via agent run"),
                )
                conn.commit()
            except Exception:
                pass

    except Exception as e:
        state["errors"].append(str(e))
        state["results"].append({"success": False, "message": str(e)})

    state["current_job_index"] = idx + 1
    return state


def decide_apply_next(state: dict) -> str:
    if state["current_job_index"] >= len(state["high_fit_jobs"]):
        return "done"
    return "continue"


# ============================================================
# Follow-Up Nodes
# ============================================================
def find_stale_applications(state: dict) -> dict:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT a.id, a.job_id, j.title, j.company, a.status, a.applied_at,
               COALESCE(
                   (SELECT c.email FROM contacts c WHERE c.company = j.company ORDER BY c.id DESC LIMIT 1),
                   (SELECT c.email FROM contacts c ORDER BY c.id DESC LIMIT 1)
               ) as contact_email,
               (SELECT c.id FROM contacts c WHERE c.company = j.company ORDER BY c.id DESC LIMIT 1) as contact_id
        FROM applications a
        JOIN jobs j ON a.job_id = j.id
        WHERE a.status IN ('submitted', 'pending')
        ORDER BY a.applied_at ASC
    """)
    rows = cursor.fetchall()
    conn.close()

    stale = []
    for row in rows:
        try:
            applied = datetime.strptime(row["applied_at"][:10], "%Y-%m-%d")
            days = (datetime.now() - applied).days
            if days >= state["days_threshold"]:
                stale.append(dict(row))
                stale[-1]["days_elapsed"] = days
        except (ValueError, TypeError):
            pass
    state["stale_applications"] = stale
    state["current_index"] = 0
    state["completed"] = len(stale) == 0
    return state


def generate_followup(state: dict) -> dict:
    from llm import ask_email_agent
    import json
    app = state["stale_applications"][state["current_index"]]
    system_prompt = """You are an expert at writing professional follow-up emails.
Return valid JSON with exactly these two keys:
{"subject": "your subject line", "body": "your email body as plain text"}"""
    prompt = f"""Write a follow-up email for a job application.
Position: {app.get('title')} at {app.get('company')}
Days since application: {app.get('days_elapsed')}
Keep it professional and concise, under 100 words."""
    response = ask_email_agent(prompt, system=system_prompt, max_tokens=300)
    try:
        result = json.loads(response)
        state["draft_subject"] = result["subject"]
        state["draft_body"] = result["body"]
    except (json.JSONDecodeError, KeyError):
        state["draft_subject"] = f"Following up on {app.get('title')} at {app.get('company')}"
        state["draft_body"] = response
    return state


def send_followup(state: dict) -> dict:
    from email_sender import send_email
    from db import get_connection
    app = state["stale_applications"][state["current_index"]]
    contact_email = app.get("contact_email", "")
    sent = send_email(
        contact_email,
        state["draft_subject"],
        state["draft_body"],
    )
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO followups (application_id, draft_subject, draft_body, status, sent_at) VALUES (?, ?, ?, ?, datetime('now'))",
        (app["id"], state["draft_subject"], state["draft_body"], "sent" if sent else "failed"),
    )
    if sent and app.get("contact_id"):
        cursor.execute(
            "UPDATE emails_sent SET follow_up_count = follow_up_count + 1 WHERE contact_id = ?",
            (app["contact_id"],),
        )
    conn.commit()
    conn.close()
    state["sent_results"].append({"app_id": app["id"], "sent": sent})
    state["current_index"] += 1
    return state


def decide_next_stale(state: dict) -> str:
    if state["current_index"] >= len(state["stale_applications"]):
        return "done"
    return "continue"
