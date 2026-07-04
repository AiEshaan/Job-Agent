"""
Direct testing of AI Agent functionality
Tests each agent independently to verify core functionality
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

print("=" * 60)
print("AI AGENTS FUNCTIONALITY TESTING")
print("=" * 60)

# Test 1: Job Scraper
print("\n1. Job Scraping Agent")
print("-" * 40)
try:
    from job_scraper import scrape_greenhouse_jobs
    print("  ✓ Job scraper module imported successfully")
    
    # Test with small sample (try a company that exists on Greenhouse)
    try:
        results = scrape_greenhouse_jobs("airbnb")
        print(f"  ✓ Scraped {len(results)} jobs from Airbnb")
        if results:
            print(f"  Sample job: {results[0].get('title', 'N/A')}")
    except Exception as e:
        print(f"  ✗ Scraping failed: {str(e)[:100]}")
except Exception as e:
    print(f"  ✗ Module import failed: {e}")

# Test 2: ATS Scorer
print("\n2. ATS Scoring Agent")
print("-" * 40)
try:
    from agents.ats_scorer import score_resume
    print("  ✓ ATS scorer module imported successfully")
    
    try:
        result = score_resume(
            job_description="Looking for Python developer with FastAPI experience",
            resume_text="Software Engineer with 5 years experience in Python and FastAPI",
            job_id=1
        )
        print(f"  ✓ ATS Score: {result.get('score', 'N/A')}")
        print(f"  ✓ Missing keywords: {len(result.get('missing_keywords', []))}")
        print(f"  ✓ Suggestions: {len(result.get('suggestions', []))}")
    except Exception as e:
        print(f"  ✗ Scoring failed: {str(e)[:100]}")
except Exception as e:
    print(f"  ✗ Module import failed: {e}")

# Test 3: Cover Letter Generator
print("\n3. Cover Letter Generator Agent")
print("-" * 40)
try:
    from agents.cover_letter import generate_cover_letter
    print("  ✓ Cover letter module imported successfully")
    
    try:
        letter = generate_cover_letter(
            job_title="Senior Python Developer",
            company="Tech Company",
            job_description="Looking for senior Python developer with FastAPI experience",
            company_research="Tech Company is a startup in AI",
            tone="professional",
            user_id=1
        )
        print(f"  ✓ Cover letter generated: {len(letter)} characters")
        print(f"  First 100 chars: {letter[:100]}...")
    except Exception as e:
        print(f"  ✗ Generation failed: {str(e)[:100]}")
except Exception as e:
    print(f"  ✗ Module import failed: {e}")

# Test 4: Cold Email Generator
print("\n4. Cold Email Generator Agent")
print("-" * 40)
try:
    from agents.cover_letter import generate_cold_email
    print("  ✓ Cold email module imported successfully")
    
    try:
        email = generate_cold_email(
            recruiter_name="John Recruiter",
            company="Tech Company",
            job_title="Senior Developer",
            custom_message="Interested in opportunities",
            user_id=1
        )
        print(f"  ✓ Cold email generated: {len(email)} characters")
        print(f"  First 100 chars: {email[:100]}...")
    except Exception as e:
        print(f"  ✗ Generation failed: {str(e)[:100]}")
except Exception as e:
    print(f"  ✗ Module import failed: {e}")

# Test 5: Recruiter Finder
print("\n5. Recruiter Finder Agent")
print("-" * 40)
try:
    from agents.recruiter_finder import find_recruiters
    print("  ✓ Recruiter finder module imported successfully")
    
    try:
        recruiters = find_recruiters(
            company="Stripe",
            domain="stripe.com",
            title_hints=["recruiter", "talent", "hr"]
        )
        print(f"  ✓ Found {len(recruiters)} potential recruiters")
        if recruiters:
            print(f"  Sample: {recruiters[0].get('name', 'N/A')}")
    except Exception as e:
        print(f"  ✗ Finder failed: {str(e)[:100]}")
except Exception as e:
    print(f"  ✗ Module import failed: {e}")

# Test 6: Resume Parser
print("\n6. Resume Parser Agent")
print("-" * 40)
try:
    from agents.resume_parser import parse_resume
    print("  ✓ Resume parser module imported successfully")
    
    # Check if resume file exists
    resume_path = "data/resume.pdf"
    if os.path.exists(resume_path):
        try:
            parsed = parse_resume(resume_path)
            print(f"  ✓ Resume parsed successfully")
            print(f"  Extracted text length: {len(parsed.get('text', ''))}")
        except Exception as e:
            print(f"  ✗ Parsing failed: {str(e)[:100]}")
    else:
        print(f"  ℹ No resume file found at {resume_path}")
except Exception as e:
    print(f"  ✗ Module import failed: {e}")

# Test 7: Email Drafter
print("\n7. Email Drafter")
print("-" * 40)
try:
    from email_drafter import draft_cold_email
    print("  ✓ Email drafter module imported successfully")
    
    try:
        draft = draft_cold_email(
            contact_name="John Recruiter",
            contact_company="Tech Company",
            contact_title="Senior Developer",
            custom_message="Job inquiry",
            user_id=1
        )
        print(f"  ✓ Email drafted: {len(str(draft))} characters")
        print(f"  Draft keys: {draft.keys() if isinstance(draft, dict) else 'not a dict'}")
    except Exception as e:
        print(f"  ✗ Drafting failed: {str(e)[:100]}")
except Exception as e:
    print(f"  ✗ Module import failed: {e}")

# Test 8: LLM Configuration
print("\n8. LLM Configuration")
print("-" * 40)
try:
    from llm import get_router, ask_coding_agent, ask_resume_agent, ask_email_agent
    print("  ✓ LLM module imported successfully")
    
    try:
        router = get_router()
        print(f"  ✓ LLM Router configured: {type(router).__name__}")
        
        # Test a simple LLM call
        test_response = ask_coding_agent("Say 'test'")
        print(f"  ✓ Coding agent test: {test_response[:50]}...")
    except Exception as e:
        print(f"  ✗ LLM test failed: {str(e)[:100]}")
except Exception as e:
    print(f"  ✗ Module import failed: {e}")

# Test 9: LangGraph Agents
print("\n9. LangGraph Agent Workflows")
print("-" * 40)
try:
    from agents.graphs import build_cold_email_graph, build_follow_up_graph, get_graph
    print("  ✓ LangGraph modules imported successfully")
    
    try:
        cold_graph = build_cold_email_graph()
        print(f"  ✓ Cold email graph built: {type(cold_graph).__name__}")
        
        follow_graph = build_follow_up_graph()
        print(f"  ✓ Follow-up graph built: {type(follow_graph).__name__}")
        
        # Test graph getter
        job_graph = get_graph("job_discovery")
        print(f"  ✓ Job discovery graph retrieved: {type(job_graph).__name__}")
    except Exception as e:
        print(f"  ✗ Graph building failed: {str(e)[:100]}")
except Exception as e:
    print(f"  ✗ LangGraph import failed: {e}")

print("\n" + "=" * 60)
print("AGENT TESTING COMPLETE")
print("=" * 60)