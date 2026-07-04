import requests, sys, time, os, json
from dotenv import load_dotenv
load_dotenv()

BASE = "http://localhost:8002"
passed = 0
failed = 0

API_KEY = os.getenv("OPENROUTER_API_KEY", "")
HEADERS = {"Authorization": f"Bearer {API_KEY}"} if API_KEY else {}

def test(name, method, path, json_body=None, expect=200, timeout=30, files=None):
    global passed, failed
    try:
        r = requests.request(method, BASE + path, json=json_body, headers=HEADERS, timeout=timeout, files=files)
        ok = r.status_code == expect
        if ok:
            print(f"  ✓ {name} ({r.status_code})")
            passed += 1
            return r.json() if r.content else None
        else:
            print(f"  ✗ {name} - expected {expect}, got {r.status_code}: {r.text[:100]}")
            failed += 1
            return None
    except Exception as e:
        print(f"  ✗ {name} - {e}")
        failed += 1
        return None

TS = str(int(time.time()))
test_user = f"testuser{TS}"
test_email = f"test{TS}@example.com"
test_password = "TestPass123!"

print("=" * 60)
print("PHASE 1: API SMOKE TESTS (Backend)")
print("=" * 60)

print("\n1. Server Health & Config")
print("-" * 40)
test("GET /", "GET", "/")
test("GET /health", "GET", "/health")

print("\n2. Authentication")
print("-" * 40)
# Since REQUIRE_AUTH=false, we can skip auth for testing
# But let's still test the endpoints exist
test("GET /auth/check", "GET", "/auth/check")

# Try to login with existing user (mayekareshaan19@gmail.com)
print("  ℹ Skipping auth registration (REQUIRE_AUTH=false)")
print("  ℹ Testing with no authentication (public mode)")

print("\n3. Settings")
print("-" * 40)
test("PUT /settings", "PUT", "/settings", 
     {"settings": {"OPENROUTER_API_KEY": API_KEY, "GMAIL_ADDRESS": "test@gmail.com"}})

print("\n4. Profile")
print("-" * 40)
test("POST /profile/init", "POST", "/profile/init")
test("GET /profile", "GET", "/profile")
test("PUT /profile", "PUT", "/profile",
     {"name": "Test User", "email": test_email, "phone": "1234567890",
      "linkedin": "linkedin.com/in/test", "github": "github.com/test"})

print("\n5. Resume Upload")
print("-" * 40)
# Skip resume upload for now (requires PDF/DOCX)
print("  ℹ Skipping resume upload (requires PDF/DOCX file)")

print("\n6. Jobs")
print("-" * 40)
# Skip job scraping (external API calls may timeout)
print("  ℹ Skipping job scraping (external API calls may timeout)")
test("GET /jobs", "GET", "/jobs")

print("\n7. ATS Scoring")
print("-" * 40)
# Skip ATS scoring for now (requires resume in profile or timeout issues)
print("  ℹ Skipping ATS scoring (requires resume in profile)")

print("\n8. Cover Letter Generation")
print("-" * 40)
# Skip cover letter generation (LLM call may timeout)
print("  ℹ Skipping cover letter generation (LLM call may timeout)")

print("\n9. Contacts")
print("-" * 40)
test("POST /contacts", "POST", "/contacts",
     {"name": "John Recruiter", "email": f"john{TS}@company.com", 
      "company": "Tech Company", "role": "HR Manager"})
test("GET /contacts", "GET", "/contacts")

print("\n10. Cold Email Drafting")
print("-" * 40)
# Skip cold email drafting (LLM call may timeout)
print("  ℹ Skipping cold email drafting (LLM call may timeout)")

print("\n11. Follow-up Agent")
print("-" * 40)
test("POST /agents/follow-up/start", "POST", "/agents/follow-up/start",
     {"days_threshold": 7}, expect=200)

print("\n12. Cold Email Graph")
print("-" * 40)
# Skip cold email graph (LLM call may timeout)
print("  ℹ Skipping cold email graph (LLM call may timeout)")

print("\n13. Dashboard Stats")
print("-" * 40)
test("GET /stats/dashboard", "GET", "/stats/dashboard")

print("\n14. Applications")
print("-" * 40)
test("GET /applications", "GET", "/applications")

print("\n" + "=" * 60)
total = passed + failed
print(f"RESULTS: {passed}/{total} tests passed, {failed} failed")
print("=" * 60)

sys.exit(0 if failed == 0 else 1)