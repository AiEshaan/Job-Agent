"""
email_finder.py
--------------
Finds email addresses for contacts at target companies using Hunter.io API.
This is part of Stage 2: Cold email agent.
"""

import requests
from typing import Optional, List, Dict
from config import HUNTER_API_KEY

def find_email(domain: str, first_name: str = None, last_name: str = None) -> Optional[Dict]:
    """
    Find email address for a person at a company using Hunter.io.
    
    Args:
        domain: Company domain (e.g., "google.com")
        first_name: Contact's first name (optional but improves accuracy)
        last_name: Contact's last name (optional but improves accuracy)
    
    Returns:
        Dictionary with email data or None if not found
    """
    if not HUNTER_API_KEY:
        print("⚠️  HUNTER_API_KEY not set in .env")
        return None
    
    url = "https://api.hunter.io/v2/email-finder"
    params = {
        "api_key": HUNTER_API_KEY,
        "domain": domain
    }
    
    if first_name:
        params["first_name"] = first_name
    if last_name:
        params["last_name"] = last_name
    
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        
        if data.get("data", {}).get("email"):
            return {
                "email": data["data"]["email"],
                "confidence": data["data"].get("score", 0),
                "source": "hunter"
            }
        return None
    except requests.RequestException as e:
        print(f"Error finding email: {e}")
        return None

def domain_search(domain: str) -> List[Dict]:
    """
    Search for all email addresses at a domain using Hunter.io.
    
    Args:
        domain: Company domain (e.g., "google.com")
    
    Returns:
        List of dictionaries with email information
    """
    if not HUNTER_API_KEY:
        print("⚠️  HUNTER_API_KEY not set in .env")
        return []
    
    url = "https://api.hunter.io/v2/domain-search"
    params = {
        "api_key": HUNTER_API_KEY,
        "domain": domain
    }
    
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        
        emails = []
        for email_data in data.get("data", {}).get("emails", []):
            emails.append({
                "email": email_data["value"],
                "confidence": email_data.get("confidence", 0),
                "first_name": email_data.get("first_name"),
                "last_name": email_data.get("last_name"),
                "position": email_data.get("position"),
                "source": "hunter"
            })
        
        return emails
    except requests.RequestException as e:
        print(f"Error searching domain: {e}")
        return []

def verify_email(email: str) -> Dict:
    """
    Verify if an email address is deliverable using Hunter.io.
    
    Args:
        email: Email address to verify
    
    Returns:
        Dictionary with verification results
    """
    if not HUNTER_API_KEY:
        print("⚠️  HUNTER_API_KEY not set in .env")
        return {"status": "unknown"}
    
    url = "https://api.hunter.io/v2/email-verifier"
    params = {
        "api_key": HUNTER_API_KEY,
        "email": email
    }
    
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        
        return {
            "status": data["data"].get("status"),  # deliverable, undeliverable, risky, unknown
            "score": data["data"].get("score", 0),
            "source": "hunter"
        }
    except requests.RequestException as e:
        print(f"Error verifying email: {e}")
        return {"status": "unknown"}


if __name__ == "__main__":
    # Test the email finder
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python email_finder.py <domain> [first_name] [last_name]")
        print("Example: python email_finder.py google.com John Doe")
        sys.exit(1)
    
    domain = sys.argv[1]
    first_name = sys.argv[2] if len(sys.argv) > 2 else None
    last_name = sys.argv[3] if len(sys.argv) > 3 else None
    
    print(f"Finding email for {first_name or ''} {last_name or ''} @ {domain}...")
    result = find_email(domain, first_name, last_name)
    
    if result:
        print(f"✅ Found: {result['email']} (confidence: {result['confidence']})")
    else:
        print("❌ No email found")
        
        # Try domain search as fallback
        print(f"\nSearching for all emails at {domain}...")
        emails = domain_search(domain)
        if emails:
            print(f"Found {len(emails)} emails:")
            for email in emails[:5]:  # Show first 5
                print(f"  - {email['email']} ({email.get('position', 'Unknown')})")
        else:
            print("No emails found")