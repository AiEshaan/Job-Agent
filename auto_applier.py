"""
auto_applier.py
--------------
Automatically applies to jobs using Playwright browser automation.
Supports: Greenhouse, Lever, Workday, iCIMS, Ashby, SmartRecruiters,
Jobvite, SuccessFactors, and generic ATS forms.
"""

import asyncio
import shutil
from playwright.async_api import async_playwright, Browser, Page
from typing import Dict, Optional, List
from llm import ask_email_agent
from resume_selector import select_resume, resolve_resume_path
from utils import load_profile
import json
import os


def check_playwright_installed() -> bool:
    """Check if Playwright browsers are installed."""
    return shutil.which("playwright") is not None


async def scrape_job_description(page: Page) -> str:
    """Extracts job description text from the page."""
    selectors = [
        '[class*="description"]',
        '[class*="content"]',
        '[data-testid*="description"]',
        '[id*="description"]',
        '.job-description',
        '#job-description',
    ]
    for sel in selectors:
        elements = page.locator(sel).all()
        for element in elements:
            text = await element.inner_text()
            if len(text) > 100:
                return text[:3000]
    # Fallback: get main content area
    main = page.locator('main, [role="main"], article').first
    if await main.is_visible():
        return (await main.inner_text())[:3000]
    return ""


async def generate_cover_letter_from_text(job_description: str, profile: dict) -> str:
    """Generate a personalized cover letter from job description text."""
    try:
        system_prompt = """You are an expert at writing compelling cover letters.
Your cover letters are:
- Personalized to the specific job and company
- Highlight relevant skills and experience
- Professional and concise (under 300 words)
- Include a call to action"""

        prompt = f"""Write a cover letter for this job:

JOB DESCRIPTION:
{job_description}

MY PROFILE:
- Name: {profile.get('name')}
- Target roles: {', '.join(profile.get('target_roles', []))}
- Skills: {', '.join(profile.get('skills', []))}
- Experience: {len(profile.get('experience', []))} positions
- Summary: {profile.get('summary', '')}

EXPERIENCE:
{json.dumps(profile.get('experience', []), indent=2)}

Write a compelling cover letter that connects my experience to this role."""

        return ask_email_agent(prompt, system=system_prompt, max_tokens=600)
    except Exception as e:
        print(f"  Error generating cover letter: {e}")
        return "I am excited to apply for this position and believe my skills and experience make me a strong candidate."


async def _fill_common_fields(page: Page, profile: dict) -> None:
    """Fill common application form fields (name, email, phone, etc.)."""
    field_map = [
        ('input[name*="first"], input[id*="first"], input[placeholder*="first" i]', profile.get('name', '').split()[0] if profile.get('name') else ''),
        ('input[name*="last"], input[id*="last"], input[placeholder*="last" i]', profile.get('name', '').split()[-1] if profile.get('name') and len(profile.get('name', '').split()) > 1 else ''),
        ('input[name*="name"], input[id*="name"], input[placeholder*="name" i]', profile.get('name', '')),
        ('input[name*="email"], input[type="email"], input[id*="email"]', profile.get('email', '')),
        ('input[name*="phone"], input[type="tel"], input[id*="phone"]', profile.get('phone', '')),
        ('input[name*="location"], input[id*="location"], input[placeholder*="location" i]', profile.get('location', '')),
        ('input[name*="linkedin"], input[id*="linkedin"], input[placeholder*="linkedin" i]', profile.get('linkedin', '')),
        ('input[name*="github"], input[id*="github"], input[placeholder*="github" i]', profile.get('github', '')),
        ('input[name*="website"], input[id*="website"], input[placeholder*="website" i]', profile.get('linkedin', '')),
        ('input[name*="url"], input[id*="url"], input[placeholder*="url" i]', profile.get('linkedin', '')),
    ]
    for selector, value in field_map:
        if not value:
            continue
        try:
            el = page.locator(selector).first
            if await el.is_visible():
                await el.fill(value)
        except Exception:
            pass


async def _upload_resume(page: Page, job_title: str, job_description: str) -> bool:
    """Try to upload a resume file. Returns True if uploaded."""
    resume_entry = select_resume(job_title, job_description)
    resume_path = resolve_resume_path(resume_entry)
    if not resume_path:
        fallback = os.path.join(os.path.dirname(__file__), 'data', 'resume.pdf')
        if os.path.exists(fallback):
            resume_path = fallback
    if not resume_path:
        return False
    try:
        file_input = page.locator('input[type="file"]').first
        if await file_input.is_visible():
            await file_input.set_input_files(resume_path)
            print(f"  Uploaded resume: {resume_path}")
            return True
    except Exception:
        pass
    return False


async def _fill_cover_letter(page: Page, job_description: str, profile: dict) -> None:
    """Fill cover letter textarea if present."""
    selectors = [
        'textarea[name*="cover"]',
        'textarea[id*="cover"]',
        'textarea[placeholder*="cover" i]',
        'textarea[placeholder*="letter" i]',
        '[contenteditable*="cover"]',
    ]
    for sel in selectors:
        try:
            el = page.locator(sel).first
            if await el.is_visible():
                cover_letter = await generate_cover_letter_from_text(job_description, profile)
                await el.fill(cover_letter)
                print(f"  Generated cover letter")
                return
        except Exception:
            pass


async def _click_apply(page: Page) -> bool:
    """Click an Apply button if visible. Returns True if clicked."""
    selectors = [
        'text=Apply for this job',
        'text=Apply Now',
        'text=Apply',
        ':has-text("Apply")',
        'a[href*="apply"]',
        'button[data-apply]',
    ]
    for sel in selectors:
        try:
            el = page.locator(sel).first
            if await el.is_visible():
                await el.click()
                await page.wait_for_load_state("networkidle")
                return True
        except Exception:
            pass
    return False


async def _submit_form(page: Page) -> bool:
    """Click submit button. Returns True if clicked."""
    selectors = [
        'button[type="submit"]',
        'input[type="submit"]',
        'button:has-text("Submit")',
        'button:has-text("Apply")',
        'button:has-text("Send")',
        'button:has-text("Save")',
    ]
    for sel in selectors:
        try:
            el = page.locator(sel).first
            if await el.is_visible():
                await el.click()
                await page.wait_for_load_state("networkidle")
                return True
        except Exception:
            pass
    return False


# ============================================================
# Platform-specific handlers
# ============================================================

async def apply_to_greenhouse_job(job_url: str, profile: dict, headless: bool = True) -> Dict:
    """Apply to a job on Greenhouse."""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=headless)
        page = await browser.new_page()
        try:
            print(f"  Navigating to {job_url}...")
            await page.goto(job_url, wait_until="networkidle")
            await _click_apply(page)
            job_title = (await page.title()) or ""
            job_description = await scrape_job_description(page)
            print(f"  Filling out application form...")
            await _fill_common_fields(page, profile)
            await _upload_resume(page, job_title, job_description)
            await _fill_cover_letter(page, job_description, profile)
            if await _submit_form(page):
                print(f"  Application submitted")
                await browser.close()
                return {"success": True, "message": "Application submitted successfully"}
            await browser.close()
            return {"success": False, "message": "Could not find submit button"}
        except Exception as e:
            print(f"  Error applying to job: {e}")
            await browser.close()
            return {"success": False, "message": str(e)}


async def apply_to_lever_job(job_url: str, profile: dict, headless: bool = True) -> Dict:
    """Apply to a job on Lever."""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=headless)
        page = await browser.new_page()
        try:
            print(f"  Navigating to {job_url}...")
            await page.goto(job_url, wait_until="networkidle")
            await _click_apply(page)
            job_title = (await page.title()) or ""
            job_description = await scrape_job_description(page)
            print(f"  Filling out application form...")
            await _fill_common_fields(page, profile)
            await _upload_resume(page, job_title, job_description)
            await _fill_cover_letter(page, job_description, profile)
            if await _submit_form(page):
                print(f"  Application submitted")
                await browser.close()
                return {"success": True, "message": "Application submitted successfully"}
            await browser.close()
            return {"success": False, "message": "Could not find submit button"}
        except Exception as e:
            print(f"  Error applying to job: {e}")
            await browser.close()
            return {"success": False, "message": str(e)}


async def apply_to_workday_job(job_url: str, profile: dict, headless: bool = True) -> Dict:
    """Apply to a job on Workday (Amazon, Microsoft, Walmart, etc.)."""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=headless)
        page = await browser.new_page()
        try:
            print(f"  Navigating to {job_url}...")
            await page.goto(job_url, wait_until="networkidle")
            await _click_apply(page)
            job_title = (await page.title()) or ""
            job_description = await scrape_job_description(page)
            print(f"  Filling out Workday application form...")
            # Workday uses specific selectors
            workday_fields = [
                ('input[data-automation-id*="name" i], input[aria-label*="name" i]', profile.get('name', '')),
                ('input[data-automation-id*="email" i], input[aria-label*="email" i]', profile.get('email', '')),
                ('input[data-automation-id*="phone" i], input[aria-label*="phone" i]', profile.get('phone', '')),
                ('input[data-automation-id*="location" i], input[aria-label*="location" i]', profile.get('location', '')),
                ('input[data-automation-id*="linkedin" i], input[aria-label*="linkedin" i]', profile.get('linkedin', '')),
            ]
            for selector, value in workday_fields:
                if not value:
                    continue
                try:
                    el = page.locator(selector).first
                    if await el.is_visible():
                        await el.fill(value)
                except Exception:
                    pass
            await _upload_resume(page, job_title, job_description)
            await _fill_cover_letter(page, job_description, profile)
            # Workday multi-step: click through pages
            for _ in range(5):
                next_btn = page.locator('button[data-automation-id*="next" i], button:has-text("Next"), button:has-text("Continue")').first
                if await next_btn.is_visible():
                    await next_btn.click()
                    await page.wait_for_load_state("networkidle")
                else:
                    break
            if await _submit_form(page):
                print(f"  Application submitted")
                await browser.close()
                return {"success": True, "message": "Application submitted successfully"}
            await browser.close()
            return {"success": False, "message": "Could not find submit button"}
        except Exception as e:
            print(f"  Error applying to job: {e}")
            await browser.close()
            return {"success": False, "message": str(e)}


async def apply_to_icims_job(job_url: str, profile: dict, headless: bool = True) -> Dict:
    """Apply to a job on iCIMS."""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=headless)
        page = await browser.new_page()
        try:
            print(f"  Navigating to {job_url}...")
            await page.goto(job_url, wait_until="networkidle")
            await _click_apply(page)
            job_title = (await page.title()) or ""
            job_description = await scrape_job_description(page)
            print(f"  Filling out iCIMS application form...")
            await _fill_common_fields(page, profile)
            await _upload_resume(page, job_title, job_description)
            await _fill_cover_letter(page, job_description, profile)
            if await _submit_form(page):
                print(f"  Application submitted")
                await browser.close()
                return {"success": True, "message": "Application submitted successfully"}
            await browser.close()
            return {"success": False, "message": "Could not find submit button"}
        except Exception as e:
            print(f"  Error applying to job: {e}")
            await browser.close()
            return {"success": False, "message": str(e)}


async def apply_to_ashby_job(job_url: str, profile: dict, headless: bool = True) -> Dict:
    """Apply to a job on Ashby."""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=headless)
        page = await browser.new_page()
        try:
            print(f"  Navigating to {job_url}...")
            await page.goto(job_url, wait_until="networkidle")
            await _click_apply(page)
            job_title = (await page.title()) or ""
            job_description = await scrape_job_description(page)
            print(f"  Filling out Ashby application form...")
            await _fill_common_fields(page, profile)
            await _upload_resume(page, job_title, job_description)
            await _fill_cover_letter(page, job_description, profile)
            if await _submit_form(page):
                print(f"  Application submitted")
                await browser.close()
                return {"success": True, "message": "Application submitted successfully"}
            await browser.close()
            return {"success": False, "message": "Could not find submit button"}
        except Exception as e:
            print(f"  Error applying to job: {e}")
            await browser.close()
            return {"success": False, "message": str(e)}


async def apply_to_smartrecruiters_job(job_url: str, profile: dict, headless: bool = True) -> Dict:
    """Apply to a job on SmartRecruiters."""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=headless)
        page = await browser.new_page()
        try:
            print(f"  Navigating to {job_url}...")
            await page.goto(job_url, wait_until="networkidle")
            await _click_apply(page)
            job_title = (await page.title()) or ""
            job_description = await scrape_job_description(page)
            print(f"  Filling out SmartRecruiters application form...")
            await _fill_common_fields(page, profile)
            await _upload_resume(page, job_title, job_description)
            await _fill_cover_letter(page, job_description, profile)
            if await _submit_form(page):
                print(f"  Application submitted")
                await browser.close()
                return {"success": True, "message": "Application submitted successfully"}
            await browser.close()
            return {"success": False, "message": "Could not find submit button"}
        except Exception as e:
            print(f"  Error applying to job: {e}")
            await browser.close()
            return {"success": False, "message": str(e)}


async def apply_to_jobvite_job(job_url: str, profile: dict, headless: bool = True) -> Dict:
    """Apply to a job on Jobvite."""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=headless)
        page = await browser.new_page()
        try:
            print(f"  Navigating to {job_url}...")
            await page.goto(job_url, wait_until="networkidle")
            await _click_apply(page)
            job_title = (await page.title()) or ""
            job_description = await scrape_job_description(page)
            print(f"  Filling out Jobvite application form...")
            await _fill_common_fields(page, profile)
            await _upload_resume(page, job_title, job_description)
            await _fill_cover_letter(page, job_description, profile)
            if await _submit_form(page):
                print(f"  Application submitted")
                await browser.close()
                return {"success": True, "message": "Application submitted successfully"}
            await browser.close()
            return {"success": False, "message": "Could not find submit button"}
        except Exception as e:
            print(f"  Error applying to job: {e}")
            await browser.close()
            return {"success": False, "message": str(e)}


async def apply_to_generic_job(job_url: str, profile: dict, headless: bool = True) -> Dict:
    """Generic handler: tries common form patterns for any ATS."""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=headless)
        page = await browser.new_page()
        try:
            print(f"  Navigating to {job_url}...")
            await page.goto(job_url, wait_until="networkidle")
            await _click_apply(page)
            job_title = (await page.title()) or ""
            job_description = await scrape_job_description(page)
            print(f"  Filling out application form (generic)...")
            await _fill_common_fields(page, profile)
            await _upload_resume(page, job_title, job_description)
            await _fill_cover_letter(page, job_description, profile)
            if await _submit_form(page):
                print(f"  Application submitted")
                await browser.close()
                return {"success": True, "message": "Application submitted successfully"}
            await browser.close()
            return {"success": False, "message": "Could not find submit button or form"}
        except Exception as e:
            print(f"  Error applying to job: {e}")
            await browser.close()
            return {"success": False, "message": str(e)}


# ============================================================
# Platform detection + routing
# ============================================================

PLATFORM_HANDLERS = {
    'greenhouse.io': apply_to_greenhouse_job,
    'lever.co': apply_to_lever_job,
    'myworkdayjobs.com': apply_to_workday_job,
    'workday.com': apply_to_workday_job,
    'icims.com': apply_to_icims_job,
    'ashbyhq.com': apply_to_ashby_job,
    'smartrecruiters.com': apply_to_smartrecruiters_job,
    'jobvite.com': apply_to_jobvite_job,
}


def detect_platform(url: str) -> str:
    """Detect ATS platform from URL."""
    url_lower = url.lower()
    for domain, handler in PLATFORM_HANDLERS.items():
        if domain in url_lower:
            return domain
    return 'generic'


async def apply_to_job(job_url: str, profile: dict = None, headless: bool = True, user_id: int = 1) -> Dict:
    """
    Apply to a job by detecting the platform and using the appropriate method.
    Supports Greenhouse, Lever, Workday, iCIMS, Ashby, SmartRecruiters,
    Jobvite, and generic ATS forms.
    """
    if profile is None:
        profile = load_profile(user_id)

    print(f"\nApplying to job at {job_url}...")

    platform = detect_platform(job_url)
    handler = PLATFORM_HANDLERS.get(platform, apply_to_generic_job)

    try:
        return await handler(job_url, profile, headless)
    except Exception as e:
        print(f"  Platform-specific handler failed, trying generic: {e}")
        try:
            return await apply_to_generic_job(job_url, profile, headless)
        except Exception as e2:
            return {"success": False, "message": str(e2)}


def apply_to_jobs_sync(job_urls: List[str], headless: bool = True, user_id: int = 1) -> List[Dict]:
    """Synchronous wrapper for applying to multiple jobs."""
    profile = load_profile(user_id)

    async def apply_all():
        results = []
        for url in job_urls:
            result = await apply_to_job(url, profile=profile, headless=headless, user_id=user_id)
            results.append(result)
        return results

    return asyncio.run(apply_all())


def record_application_in_db(job_id: int, status: str = "submitted", notes: str = "") -> int:
    """Record a job application in the database."""
    from db import get_connection
    import sqlite3

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            INSERT INTO applications (job_id, status, notes, applied_at)
            VALUES (?, ?, ?, datetime('now'))
        """, (job_id, status, notes))
        conn.commit()
        app_id = cursor.lastrowid
        print(f"  Recorded application in database (ID: {app_id})")
        return app_id
    except sqlite3.Error as e:
        print(f"  Error recording application: {e}")
        return -1
    finally:
        conn.close()


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python auto_applier.py <job_url> [--headless]")
        print("Supported platforms: Greenhouse, Lever, Workday, iCIMS, Ashby,")
        print("  SmartRecruiters, Jobvite, and generic ATS forms.")
        sys.exit(1)

    job_url = sys.argv[1]
    headless = "--no-headless" not in sys.argv

    result = apply_to_jobs_sync([job_url], headless=headless)[0]

    print(f"\n{'='*60}")
    print(f"RESULT: {result['message']}")
    print(f"{'='*60}")
