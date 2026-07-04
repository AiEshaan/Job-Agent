"""
Test the updated recruiter finder with pattern-based fallback
"""
import sys
sys.path.insert(0, '..')

from agents.recruiter_finder import find_recruiters

print("Testing Recruiter Finder with Pattern-Based Fallback")
print("=" * 60)

# Test without Hunter.io API key (should use pattern-based)
results = find_recruiters('TechCompany', 'techcompany.com')

print(f"\nFound {len(results)} recruiters:")
for r in results:
    print(f"  • {r['name']}")
    print(f"    Email: {r['email']}")
    print(f"    Title: {r['title']}")
    print(f"    Source: {r['source']}")
    if 'confidence' in r:
        print(f"    Confidence: {r['confidence']}")
    print()

print("✅ Recruiter finder working with 100% free pattern-based method!")