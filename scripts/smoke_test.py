import requests, sys, time, os
from dotenv import load_dotenv
load_dotenv()

BASE = "http://localhost:8000"
passed = 0
failed = 0

API_KEY = os.getenv("OPENROUTER_API_KEY", "")
HEADERS = {"Authorization": f"Bearer {API_KEY}"} if API_KEY else {}

def test(name, method, path, json_body=None, expect=200, timeout=5):
    global passed, failed
    try:
        r = requests.request(method, BASE + path, json=json_body, headers=HEADERS, timeout=timeout)
        ok = r.status_code == expect
        if ok:
            print(f"  OK {name} ({r.status_code})")
            passed += 1
        else:
            print(f"  FAIL {name} - expected {expect}, got {r.status_code}: {r.text[:60]}")
            failed += 1
    except Exception as e:
        print(f"  FAIL {name} - {e}")
        failed += 1

TS = str(int(time.time()))

print("Smoke Test")
print("=" * 50)

print("\n1. Health & Config")
test("health", "GET", "/health")
test("settings", "GET", "/settings")

print("\n2. Profile")
test("init", "POST", "/profile/init")
test("get", "GET", "/profile")
test("update", "PUT", "/profile", {"name":"T","email":"t@t.com"})

print("\n3. Contacts")
test("list", "GET", "/contacts")
test("create", "POST", "/contacts", {"name":"Bob","email":"b"+TS+"@x.com","company":"X"})
test("create dup", "POST", "/contacts", {"name":"Bob","email":"b"+TS+"@x.com","company":"X"}, expect=400)

print("\n4. Jobs")
test("list", "GET", "/jobs")

print("\n5. Stats")
test("dashboard", "GET", "/stats/dashboard")

print("\n6. Applications")
test("list", "GET", "/applications")

print("\n7. Edge cases")
test("contact 404", "GET", "/contacts/9999", expect=404)
test("status 404", "GET", "/agents/follow-up/status/x", expect=404)

total = passed + failed
print(f"\n{passed}/{total} passed, {failed} failed")
sys.exit(0 if failed == 0 else 1)
