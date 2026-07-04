"""
job_scraper.py
--------------
Scrapes job listings from various job boards and company career pages.
This is part of Stage 3: Job scraper.
"""

import requests
import json
import re
import time
from typing import List, Dict, Optional
from datetime import datetime
from llm import ask_resume_agent
from db import get_connection
from utils import load_profile

SCRAPE_TIMEOUT = 10
SCRAPE_DELAY_BETWEEN_COMPANIES = 2

def scrape_greenhouse_jobs(company: str) -> List[Dict]:
    """
    Scrape jobs from a company's Greenhouse career page.
    
    Args:
        company: Company name (used to construct Greenhouse URL)
    
    Returns:
        List of job dictionaries
    """
    # Greenhouse API URL: https://boards-api.greenhouse.io/v1/boards/{company}/jobs?content=true
    url = f"https://boards-api.greenhouse.io/v1/boards/{company}/jobs?content=true"
    
    try:
        response = requests.get(url, timeout=SCRAPE_TIMEOUT)
        response.raise_for_status()
        
        data = response.json()
        jobs = []
        
        for job in data.get('jobs', []):
            # Extract location info
            location_name = "Unknown"
            if job.get('location'):
                location_name = job['location'].get('name', 'Unknown')
            
            jobs.append({
                'title': job.get('title'),
                'company': company,
                'url': f"https://boards.greenhouse.io/{company}/jobs/{job.get('id')}",
                'location': location_name,
                'description': job.get('content', ''),
                'source': 'greenhouse'
            })
        
        return jobs
    except Exception as e:
        print(f"Error scraping Greenhouse for {company}: {e}")
        return []

def scrape_lever_jobs(company: str) -> List[Dict]:
    """
    Scrape jobs from a company's Lever career page.
    
    Args:
        company: Company name (used to construct Lever URL)
    
    Returns:
        List of job dictionaries
    """
    # Lever URL pattern: https://jobs.lever.co/{company}
    url = f"https://jobs.lever.co/{company}"
    
    try:
        # Lever provides a JSON API
        api_url = f"https://jobs.lever.co/v0/postings/{company}"
        api_response = requests.get(api_url, timeout=SCRAPE_TIMEOUT)
        api_response.raise_for_status()
        
        jobs = []
        for job in api_response.json():
            jobs.append({
                'title': job.get('text'),
                'company': company,
                'url': f"https://jobs.lever.co/{company}/view/{job.get('id')}",
                'location': job.get('categories', {}).get('location'),
                'description': job.get('description'),
                'source': 'lever'
            })
        
        return jobs
    except Exception as e:
        print(f"Error scraping Lever for {company}: {e}")
        return []

def scrape_workable_jobs(company: str) -> List[Dict]:
    """
    Workable scraping requires authenticated API access.
    Returns empty list — use Greenhouse or Lever instead.
    """
    print(f"  Workable scraping not supported without API key. Skipping {company}.")
    return []


def scrape_ashby_jobs(company: str) -> List[Dict]:
    """
    Scrape jobs from Ashby career pages.
    Ashby uses a public API endpoint.
    """
    # Try common Ashby URL patterns
    slug = company.lower().replace(' ', '')
    urls_to_try = [
        f"https://jobs.ashbyhq.com/api/non-user-graphql?op=ApiJobBoardWithTeams",
    ]
    try:
        # Ashby public API
        response = requests.post(
            urls_to_try[0],
            json={
                "operationName": "ApiJobBoardWithTeams",
                "variables": {"organizationHostedJobsPageName": slug},
                "query": "query ApiJobBoardWithTeams($organizationHostedJobsPageName: String!) { jobBoard: jobBoardWithTeams(organizationHostedJobsPageName: $organizationHostedJobsPageName) { teams { name jobs { id title locationName employmentType } } } }"
            },
            headers={"Content-Type": "application/json"},
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
        jobs = []
        for team in data.get("data", {}).get("jobBoard", {}).get("teams", []):
            for job in team.get("jobs", []):
                jobs.append({
                    "title": job.get("title"),
                    "company": company,
                    "url": f"https://jobs.ashbyhq.com/{slug}/{job.get('id')}",
                    "location": job.get("locationName", ""),
                    "description": "",
                    "source": "ashby",
                })
        return jobs
    except Exception as e:
        print(f"  Ashby scraping failed for {company}: {e}")
        return []


def scrape_smartrecruiters_jobs(company: str) -> List[Dict]:
    """
    Scrape jobs from SmartRecruiters public API.
    """
    slug = company.lower().replace(' ', '%20')
    try:
        url = f"https://api.smartrecruiters.com/v1/companies/{slug}/postings"
        response = requests.get(url, params={"limit": 100, "offset": 0}, timeout=10)
        response.raise_for_status()
        data = response.json()
        jobs = []
        for job in data.get("content", []):
            jobs.append({
                "title": job.get("name"),
                "company": company,
                "url": job.get("ref", ""),
                "location": job.get("location", {}).get("city", "") if job.get("location") else "",
                "description": job.get("description", {}).get("text", ""),
                "source": "smartrecruiters",
            })
        return jobs
    except Exception as e:
        print(f"  SmartRecruiters scraping failed for {company}: {e}")
        return []


def scrape_jobvite_jobs(company: str) -> List[Dict]:
    """
    Scrape jobs from Jobvite public API.
    """
    slug = company.lower().replace(' ', '')
    try:
        url = f"https://api.jobvite.com/v2/company/{slug}/jobs"
        response = requests.get(url, params={"limit": 100}, timeout=10)
        response.raise_for_status()
        data = response.json()
        jobs = []
        for job in data.get("jobs", []):
            jobs.append({
                "title": job.get("title"),
                "company": company,
                "url": job.get("url", ""),
                "location": job.get("location", ""),
                "description": job.get("description", ""),
                "source": "jobvite",
            })
        return jobs
    except Exception as e:
        print(f"  Jobvite scraping failed for {company}: {e}")
        return []

def calculate_fit_score(job: Dict, profile: Dict) -> Optional[float]:
    """
    Use Claude to calculate how well a job matches the user's profile.
    
    Args:
        job: Job dictionary
        profile: User profile dictionary
    
    Returns:
        Fit score between 0 and 1, or None if scoring fails
    """
    system_prompt = """You are an expert at matching job candidates to job descriptions.
Rate the fit between a candidate's profile and a job description on a scale of 0 to 1.
Consider skills, experience, location, and role match."""

    prompt = f"""Rate the fit between this candidate and this job:

CANDIDATE PROFILE:
- Name: {profile.get('name')}
- Target roles: {', '.join(profile.get('target_roles', []))}
- Skills: {', '.join(profile.get('skills', []))}
- Location: {profile.get('location')}
- Experience: {len(profile.get('experience', []))} positions
- Summary: {profile.get('summary', '')}

JOB:
- Title: {job.get('title')}
- Company: {job.get('company')}
- Location: {job.get('location')}
- Description: {job.get('description', '')[:500]}...

Respond with only a number between 0 and 1 (e.g., 0.85)."""

    try:
        response = ask_resume_agent(prompt, system=system_prompt, max_tokens=50)
        # Extract number from response
        match = re.search(r'[\d.]+', response)
        if match:
            score = float(match.group())
            return min(max(score, 0), 1)  # Clamp between 0 and 1
    except Exception as e:
        print(f"Error calculating fit score: {e}")
    
    return None  # Return None on failure (don't default to neutral)

def save_job_to_db(job: Dict, fit_score: Optional[float]) -> Optional[int]:
    """
    Save a job to the database if it doesn't already exist.
    
    Args:
        job: Job dictionary
        fit_score: Calculated fit score (or None if scoring failed)
    
    Returns:
        Job ID if saved/exists, None if error
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO jobs (title, company, url, description, source, fit_score)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(url) DO UPDATE SET fit_score=excluded.fit_score
        """, (
            job.get('title'),
            job.get('company'),
            job.get('url'),
            job.get('description', '')[:1000],  # Truncate long descriptions
            job.get('source'),
            fit_score if fit_score is not None else 0.0
        ))
        conn.commit()
        
        if cursor.rowcount > 0:
            job_id = cursor.lastrowid
            print(f"  ✅ Saved job: {job.get('title')} @ {job.get('company')} (fit: {fit_score:.2f})")
            return job_id
        else:
            # Job already exists, get its ID
            cursor.execute("SELECT id FROM jobs WHERE url = ?", (job.get('url'),))
            row = cursor.fetchone()
            if row:
                print(f"  ⏭️  Job already exists: {job.get('title')} @ {job.get('company')}")
                return row[0]
    except Exception as e:
        print(f"  ❌ Error saving job: {e}")
    finally:
        conn.close()
    
    return None

def scrape_company(company: str, platforms: List[str] = None, user_id: int = 1) -> List[Dict]:
    """
    Scrape jobs from a company across multiple platforms.
    
    Args:
        company: Company name
        platforms: List of platforms to try (default: all)
        user_id: User ID for profile lookup
    
    Returns:
        List of scraped job dictionaries
    """
    if platforms is None:
        platforms = ['greenhouse', 'lever', 'ashby', 'smartrecruiters', 'jobvite']
    
    all_jobs = []
    profile = load_profile(user_id)
    
    print(f"\nScraping jobs for {company}...")
    
    platform_map = {
        'greenhouse': scrape_greenhouse_jobs,
        'lever': scrape_lever_jobs,
        'workable': scrape_workable_jobs,
        'ashby': scrape_ashby_jobs,
        'smartrecruiters': scrape_smartrecruiters_jobs,
        'jobvite': scrape_jobvite_jobs,
    }
    
    for i, platform in enumerate(platforms):
        print(f"  Trying {platform}...")
        scraper = platform_map.get(platform)
        if not scraper:
            print(f"  Unknown platform: {platform}")
            continue
        
        jobs = scraper(company)
        
        # Limit to the first 5 jobs to prevent API rate-limiting and speed up execution
        for job in jobs[:5]:
            fit_score = calculate_fit_score(job, profile)
            job['fit_score'] = fit_score
            save_job_to_db(job, fit_score)
            all_jobs.append(job)
        
        if i < len(platforms) - 1:
            time.sleep(SCRAPE_DELAY_BETWEEN_COMPANIES)
    
    print(f"  📊 Found {len(all_jobs)} total jobs for {company}")
    return all_jobs

def search_jobs_by_keywords(keywords: List[str], companies: List[str] = None) -> List[Dict]:
    """
    Search for jobs matching keywords across multiple companies.
    
    Args:
        keywords: List of keywords to search for
        companies: List of companies to search (optional)
    
    Returns:
        List of matching job dictionaries
    """
    if companies is None:
        companies = []  # User would need to provide companies
    
    all_jobs = []
    for company in companies:
        jobs = scrape_company(company)
        # Filter by keywords
        for job in jobs:
            job_text = f"{job.get('title', '')} {job.get('description', '')}".lower()
            if any(keyword.lower() in job_text for keyword in keywords):
                all_jobs.append(job)
    
    return all_jobs

def get_high_fit_jobs(min_score: float = 0.7) -> List[Dict]:
    """
    Retrieve jobs from the database with fit score above threshold.
    
    Args:
        min_score: Minimum fit score (default 0.7)
    
    Returns:
        List of job dictionaries
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, title, company, url, description, fit_score, found_at
            FROM jobs
            WHERE fit_score >= ?
            ORDER BY fit_score DESC
        """, (min_score,))
        
        jobs = []
        for row in cursor.fetchall():
            jobs.append({
                'id': row[0],
                'title': row[1],
                'company': row[2],
                'url': row[3],
                'description': row[4] or '',
                'fit_score': row[5],
                'found_at': row[6]
            })
        
        return jobs
    finally:
        conn.close()


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python job_scraper.py <company_name> [platforms]")
        print("Example: python job_scraper.py google greenhouse lever")
        print("Example: python job_scraper.py google")
        sys.exit(1)
    
    company = sys.argv[1]
    platforms = sys.argv[2:] if len(sys.argv) > 2 else None
    
    jobs = scrape_company(company, platforms)
    
    print(f"\n{'='*60}")
    print(f"SUMMARY: Found {len(jobs)} jobs for {company}")
    print(f"{'='*60}")
    
    for job in jobs:
        print(f"\n{job.get('title')} @ {job.get('company')}")
        print(f"  Location: {job.get('location')}")
        print(f"  Fit Score: {job.get('fit_score', 0):.2f}")
        print(f"  URL: {job.get('url')}")