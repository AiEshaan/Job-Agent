"""
pattern_email_finder.py
-----------------------
100% FREE pattern-based email finder.
No API required - uses common email patterns to predict business emails.
This is part of Stage 2: Cold email agent (FREE alternative to Hunter.io).
"""

import re
from typing import List, Dict, Optional
from urllib.parse import urlparse
import requests

def extract_domain(company_url: str) -> str:
    """Extract domain from company URL."""
    if not company_url:
        return ""
    
    # Add protocol if missing
    if not company_url.startswith(('http://', 'https://')):
        company_url = 'https://' + company_url
    
    try:
        parsed = urlparse(company_url)
        domain = parsed.netloc
        # Remove www. if present
        if domain.startswith('www.'):
            domain = domain[4:]
        return domain
    except:
        return ""

def generate_email_patterns(first_name: str, last_name: str, domain: str) -> List[str]:
    """
    Generate common email patterns for a person at a domain.
    
    Args:
        first_name: Person's first name
        last_name: Person's last name  
        domain: Company domain (e.g., "google.com")
    
    Returns:
        List of possible email addresses
    """
    if not first_name or not last_name or not domain:
        return []
    
    # Clean names
    first = first_name.lower().strip()
    last = last_name.lower().strip()
    first_initial = first[0] if first else ""
    last_initial = last[0] if last else ""
    
    patterns = [
        # Common patterns
        f"{first}.{last}@{domain}",
        f"{first}{last}@{domain}",
        f"{first}_{last}@{domain}",
        f"{first}-{last}@{domain}",
        f"{first_initial}{last}@{domain}",
        f"{first_initial}.{last}@{domain}",
        f"{first}{last_initial}@{domain}",
        f"{first}.{last_initial}@{domain}",
        f"{first_initial}{last_initial}@{domain}",
        f"{first}@{domain}",
        f"{last}@{domain}",
        f"{first_initial}@{domain}",
        f"{last_initial}@{domain}",
        # Less common but possible
        f"{last}.{first}@{domain}",
        f"{last}{first}@{domain}",
        f"{last}_{first}@{domain}",
        f"{last}-{first}@{domain}",
        f"{last_initial}{first}@{domain}",
        f"{last_initial}.{first}@{domain}",
    ]
    
    return patterns

def verify_email_pattern(email: str) -> Dict:
    """
    Basic email pattern verification (free, no API).
    Checks if email follows valid format and domain exists.
    
    Args:
        email: Email address to verify
    
    Returns:
        Dictionary with verification results
    """
    # Basic format check
    if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
        return {
            "valid": False,
            "reason": "Invalid email format",
            "confidence": 0
        }
    
    # Extract domain
    domain = email.split('@')[1]
    
    # Check if domain has MX records (basic check)
    try:
        # This is a simple check - for production you'd want DNS MX record lookup
        # For now, we'll just check if the domain resolves
        import socket
        try:
            socket.gethostbyname(domain)
            has_dns = True
        except:
            has_dns = False
        
        return {
            "valid": has_dns,
            "reason": "Domain exists" if has_dns else "Domain does not resolve",
            "confidence": 0.7 if has_dns else 0.3,
            "method": "pattern_based"
        }
    except:
        return {
            "valid": False,
            "reason": "Verification failed",
            "confidence": 0
        }

def find_recruiter_emails(company: str, recruiter_names: List[Dict[str, str]], company_url: str = None) -> List[Dict]:
    """
    Find emails for recruiters at a company using pattern matching.
    
    Args:
        company: Company name
        recruiter_names: List of recruiter dicts with 'first_name' and 'last_name'
        company_url: Optional company website URL
    
    Returns:
        List of dictionaries with email information
    """
    # Extract domain from URL or use company name
    if company_url:
        domain = extract_domain(company_url)
    else:
        # Try to guess domain from company name
        domain = f"{company.lower().replace(' ', '').replace(',', '')}.com"
    
    if not domain:
        return []
    
    results = []
    
    for recruiter in recruiter_names:
        first_name = recruiter.get('first_name', '')
        last_name = recruiter.get('last_name', '')
        
        if not first_name or not last_name:
            continue
        
        # Generate patterns
        patterns = generate_email_patterns(first_name, last_name, domain)
        
        # Verify patterns and take the most likely one
        best_email = None
        best_confidence = 0
        
        for pattern in patterns:
            verification = verify_email_pattern(pattern)
            if verification['valid'] and verification['confidence'] > best_confidence:
                best_email = pattern
                best_confidence = verification['confidence']
        
        if best_email:
            results.append({
                'email': best_email,
                'first_name': first_name,
                'last_name': last_name,
                'confidence': best_confidence,
                'pattern': best_email.split('@')[0],
                'domain': domain,
                'source': 'pattern_based',
                'company': company
            })
    
    return results

def find_email_by_name(first_name: str, last_name: str, company_url: str) -> Optional[Dict]:
    """
    Find email for a specific person using pattern matching.
    
    Args:
        first_name: Person's first name
        last_name: Person's last name
        company_url: Company website URL
    
    Returns:
        Dictionary with email information or None
    """
    domain = extract_domain(company_url)
    if not domain:
        return None
    
    patterns = generate_email_patterns(first_name, last_name, domain)
    
    # Return the most common pattern (first.last@domain)
    if patterns:
        return {
            'email': patterns[0],  # Most common pattern
            'first_name': first_name,
            'last_name': last_name,
            'confidence': 0.6,  # Pattern-based confidence
            'pattern': patterns[0].split('@')[0],
            'domain': domain,
            'source': 'pattern_based'
        }
    
    return None

def guess_company_domain(company_name: str) -> str:
    """
    Guess company domain from company name.
    
    Args:
        company_name: Name of the company
    
    Returns:
        Likely domain (e.g., "google.com")
    """
    # Remove common suffixes and clean up
    clean_name = company_name.lower()
    clean_name = re.sub(r'\b(inc|llc|corp|corporation|ltd|limited|co|company)\b', '', clean_name)
    clean_name = clean_name.replace(' ', '').replace(',', '').replace('.', '')
    
    return f"{clean_name}.com"

if __name__ == "__main__":
    # Test the pattern-based email finder
    import sys
    
    print("🔧 Pattern-Based Email Finder (100% FREE)")
    print("=" * 50)
    
    # Test case 1: Generate patterns for a person
    print("\nTest 1: Generate email patterns")
    print("-" * 30)
    patterns = generate_email_patterns("John", "Doe", "example.com")
    print(f"Generated {len(patterns)} patterns for John Doe @ example.com:")
    for i, pattern in enumerate(patterns[:5], 1):
        print(f"  {i}. {pattern}")
    print(f"  ... and {len(patterns) - 5} more")
    
    # Test case 2: Find email for specific person
    print("\nTest 2: Find email for specific person")
    print("-" * 30)
    result = find_email_by_name("Sarah", "Johnson", "https://techcompany.com")
    if result:
        print(f"✅ Predicted email: {result['email']}")
        print(f"   Confidence: {result['confidence']}")
        print(f"   Pattern: {result['pattern']}")
    else:
        print("❌ Could not generate email")
    
    # Test case 3: Find emails for multiple recruiters
    print("\nTest 3: Find emails for recruiting team")
    print("-" * 30)
    recruiters = [
        {'first_name': 'Michael', 'last_name': 'Chen'},
        {'first_name': 'Emily', 'last_name': 'Rodriguez'},
        {'first_name': 'David', 'last_name': 'Kim'}
    ]
    results = find_recruiter_emails("TechStartup", recruiters, "https://techstartup.io")
    print(f"Found {len(results)} recruiter emails:")
    for result in results:
        print(f"  • {result['email']} ({result['first_name']} {result['last_name']})")
    
    # Test case 4: Domain extraction
    print("\nTest 4: Domain extraction")
    print("-" * 30)
    urls = [
        "https://www.google.com",
        "facebook.com", 
        "https://stripe.com",
        "airbnb.com"
    ]
    for url in urls:
        domain = extract_domain(url)
        print(f"  {url} → {domain}")
    
    print("\n✅ Pattern-based email finder is ready!")
    print("   No API required - 100% FREE")