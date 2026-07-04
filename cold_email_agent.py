"""
cold_email_agent.py
-------------------
Main orchestrator for Stage 2: Cold email agent.
Finds contacts, drafts personalized emails, and sends them via Gmail.
Tracks everything in the database to avoid duplicates.
"""

import json
import sqlite3
from typing import List, Dict, Optional
from email_finder import find_email, domain_search
from pattern_email_finder import find_email_by_name
from email_drafter import draft_cold_email
from email_sender import send_email
from db import get_connection
from config import check_config

def add_contact_to_db(name: str, email: str, company: str, title: str = None, source: str = "manual") -> int:
    """Add a contact to the database, return contact ID."""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO contacts (name, email, company, title, source)
            VALUES (?, ?, ?, ?, ?)
        """, (name, email, company, title, source))
        conn.commit()
        return cursor.lastrowid
    except sqlite3.IntegrityError:
        # Email already exists
        cursor.execute("SELECT id FROM contacts WHERE email = ?", (email,))
        return cursor.fetchone()[0]
    finally:
        conn.close()

def record_email_sent(contact_id: int, subject: str, body: str) -> int:
    """Record an email in the database, return email ID."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO emails_sent (contact_id, subject, body, status)
        VALUES (?, ?, ?, 'sent')
    """, (contact_id, subject, body))
    conn.commit()
    email_id = cursor.lastrowid
    conn.close()
    return email_id

def has_emailed_before(email: str) -> bool:
    """Check if we've already emailed this contact."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT COUNT(*) FROM emails_sent es
        JOIN contacts c ON es.contact_id = c.id
        WHERE c.email = ?
    """, (email,))
    count = cursor.fetchone()[0]
    conn.close()
    return count > 0

def process_contact(
    name: str,
    company: str,
    domain: str,
    title: str = None,
    custom_message: str = None,
    dry_run: bool = False,
    user_id: int = 1
) -> Dict:
    """
    Process a single contact: find email, draft email, send email.
    
    Args:
        name: Contact name
        company: Company name
        domain: Company domain (e.g., "google.com")
        title: Contact title (optional)
        custom_message: Custom message to include (optional)
        dry_run: If True, don't actually send the email
    
    Returns:
        Dictionary with results
    """
    print(f"\nProcessing {name} at {company}...")
    
    # Find email
    print(f"  Finding email for {name} @ {domain}...")
    email_result = find_email(domain, name.split()[0] if name else None, name.split()[-1] if name else None)
    
    if not email_result:
        # Try domain search as fallback
        print(f"  Individual search failed, trying domain search...")
        emails = domain_search(domain)
        if emails:
            email_result = emails[0]  # Use first result
            print(f"  Found via domain search: {email_result['email']}")
        else:
            print(f"  Hunter.io search failed or API key missing. Falling back to free pattern-based finder...")
            first_name = name.split()[0] if name else ""
            last_name = name.split()[-1] if len(name.split()) > 1 else ""
            email_result = find_email_by_name(first_name, last_name, f"https://www.{domain}")
            if email_result:
                print(f"  Found via pattern prediction: {email_result['email']}")
            else:
                print(f"  ❌ No email found for {name}")
                return {"success": False, "reason": "no_email_found"}
    
    email = email_result['email']
    print(f"  ✅ Found email: {email}")
    
    # Check if already emailed
    if has_emailed_before(email):
        print(f"  ⚠️  Already emailed {email} before, skipping")
        return {"success": False, "reason": "already_emailed"}
    
    # Draft email
    print(f"  Drafting personalized email...")
    email_result = draft_cold_email(name, company, title, custom_message, user_id)
    if isinstance(email_result, dict):
        email_body = email_result.get("body", "")
        subject = email_result.get("subject", f"Regarding opportunities at {company}")
    else:
        email_body = str(email_result)
        subject = f"Regarding opportunities at {company}"
    
    # Add to database
    contact_id = add_contact_to_db(name, email, company, title, "hunter")
    
    if dry_run:
        print(f"  DRY RUN - Would send email to {email}")
        print(f"  Subject: {subject}")
        print(f"  Body preview: {email_body[:100]}...")
        record_email_sent(contact_id, subject, email_body)
        return {"success": True, "dry_run": True, "email": email}
    
    # Send email
    print(f"  Sending email to {email}...")
    sent = send_email(email, subject, email_body)
    
    if sent:
        email_id = record_email_sent(contact_id, subject, email_body)
        print(f"  ✅ Email sent successfully (ID: {email_id})")
        return {"success": True, "email": email, "email_id": email_id}
    else:
        print(f"  ❌ Failed to send email")
        return {"success": False, "reason": "send_failed"}

def process_contacts_from_file(file_path: str, dry_run: bool = False) -> List[Dict]:
    """
    Process multiple contacts from a JSON file.
    
    File format:
    [
        {"name": "John Doe", "company": "Google", "domain": "google.com", "title": "Engineering Manager"},
        ...
    ]
    
    Args:
        file_path: Path to JSON file with contacts
        dry_run: If True, don't actually send emails
    
    Returns:
        List of result dictionaries
    """
    with open(file_path, 'r') as f:
        contacts = json.load(f)
    
    results = []
    for contact in contacts:
        result = process_contact(
            name=contact.get('name'),
            company=contact.get('company'),
            domain=contact.get('domain'),
            title=contact.get('title'),
            custom_message=contact.get('custom_message'),
            dry_run=dry_run
        )
        results.append(result)
    
    return results

def interactive_mode():
    """Interactive mode for adding and processing contacts manually."""
    print("=== Cold Email Agent - Interactive Mode ===")
    
    while True:
        print("\nOptions:")
        print("1. Add and process a contact")
        print("2. Process contacts from file")
        print("3. View email history")
        print("4. Exit")
        
        choice = input("\nChoose an option (1-4): ").strip()
        
        if choice == "1":
            name = input("Contact name: ").strip()
            company = input("Company: ").strip()
            domain = input("Company domain (e.g., google.com): ").strip()
            title = input("Title (optional, press Enter to skip): ").strip() or None
            custom = input("Custom message (optional, press Enter to skip): ").strip() or None
            dry = input("Dry run? (y/n): ").strip().lower() == 'y'
            
            result = process_contact(name, company, domain, title, custom, dry)
            print(f"\nResult: {result}")
            
        elif choice == "2":
            file_path = input("Path to contacts JSON file: ").strip()
            dry = input("Dry run? (y/n): ").strip().lower() == 'y'
            
            try:
                results = process_contacts_from_file(file_path, dry)
                print(f"\nProcessed {len(results)} contacts")
                success_count = sum(1 for r in results if r.get('success'))
                print(f"Successful: {success_count}/{len(results)}")
            except Exception as e:
                print(f"Error: {e}")
                
        elif choice == "3":
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT c.name, c.email, c.company, es.subject, es.sent_at, es.status
                FROM contacts c
                JOIN emails_sent es ON c.id = es.contact_id
                ORDER BY es.sent_at DESC
                LIMIT 10
            """)
            
            print("\nRecent emails:")
            for row in cursor.fetchall():
                print(f"  {row[0]} ({row[1]}) @ {row[2]}")
                print(f"    Subject: {row[3]}")
                print(f"    Status: {row[5]} @ {row[4]}")
            conn.close()
            
        elif choice == "4":
            print("Goodbye!")
            break
        else:
            print("Invalid choice")


if __name__ == "__main__":
    check_config()
    
    import sys
    
    if len(sys.argv) > 1:
        # Command line mode
        if sys.argv[1] == "interactive":
            interactive_mode()
        elif sys.argv[1] == "file":
            if len(sys.argv) < 3:
                print("Usage: python cold_email_agent.py file <contacts.json> [--dry-run]")
                sys.exit(1)
            file_path = sys.argv[2]
            dry_run = "--dry-run" in sys.argv
            results = process_contacts_from_file(file_path, dry_run)
            print(f"\nProcessed {len(results)} contacts")
        else:
            print("Usage: python cold_email_agent.py [interactive|file <contacts.json>]")
    else:
        # Default to interactive mode
        interactive_mode()