"""
agents/cover_letter.py
--------------------
Cover Letter Generator Agent.
Generates personalized, non-template cover letters using AI.
"""

import json
from typing import Optional

from llm import get_router
from utils import load_profile


def generate_cover_letter(
    job_title: str,
    company: str,
    job_description: str,
    company_research: str = "",
    tone: str = "professional",
    user_id: int = 1,
) -> str:
    """
    Generate a personalized cover letter that is NOT template-based.
    
    Args:
        job_title: Title of the job
        company: Company name
        job_description: Full job description
        company_research: Optional research about the company
        tone: professional, enthusiastic, or concise
        user_id: User ID for profile lookup
    
    Returns:
        Full cover letter text
    """
    profile = load_profile(user_id)

    system = (
        f"You write {tone} cover letters that are clearly NOT templates. "
        "Each one is uniquely tailored to the specific role and company. "
        "Connect the candidate's experience directly to the job requirements. "
        "Include specific details from their background. "
        "Keep it under 350 words. Start with 'Dear Hiring Manager,'"
    )

    prompt = f"""Write a personalized cover letter for this job.

JOB:
- Title: {job_title}
- Company: {company}
- Description: {job_description[:2000]}

{ 'COMPANY RESEARCH: ' + company_research[:500] if company_research else '' }

CANDIDATE PROFILE:
- Name: {profile.get('name', 'Candidate')}
- Skills: {', '.join(profile.get('skills', []))}
- Summary: {profile.get('summary', '')}
- Experience: {json.dumps(profile.get('experience', []), indent=2)[:500]}
{ '- Resume: ' + profile.get('resume_text', '')[:1000] if profile.get('resume_text') else '' }

Write a cover letter that:
1. Opens with genuine enthusiasm for THIS specific role at THIS company
2. Connects 2-3 specific experiences/achievements to job requirements
3. Shows you researched the company
4. Ends with a confident call to action
5. Is NOT a generic template"""

    return get_router().route("email", prompt, system, max_tokens=800)


def generate_cold_email(
    recruiter_name: str,
    company: str,
    job_title: str = "",
    custom_message: str = "",
    user_id: int = 1,
) -> str:
    """
    Generate a cold email to a recruiter about job opportunities.
    """
    profile = load_profile(user_id)

    system = "You write concise, professional cold emails to recruiters. Be respectful, direct, and value-oriented."

    prompt = f"""Write a cold email to {recruiter_name} at {company}.

{ 'I am interested in the ' + job_title + ' role.' if job_title else 'I am interested in opportunities at ' + company + '.' }

About me:
- {profile.get('name', 'Candidate')}
- Skills: {', '.join(profile.get('skills', []))[:200]}
- Summary: {profile.get('summary', '')[:200]}
{ '- Resume highlights: ' + profile.get('resume_text', '')[:300] if profile.get('resume_text') else '' }

{ 'Additional context: ' + custom_message[:300] if custom_message else '' }

Tone: Professional, concise, value-focused. Keep under 150 words."""

    return get_router().route("email", prompt, system, max_tokens=500)


if __name__ == "__main__":
    letter = generate_cover_letter(
        "Software Engineer",
        "Google",
        "Building the future of search. Need Python, Go, distributed systems.",
    )
    print(letter)
    print("\n---\n")
    email = generate_cold_email("John", "Google")
    print(email)
