"""
main.py
-------
Main orchestrator for the AI Job Agent - Stage 5: Full orchestration.
Brings together all stages: cold emails, job scraping, and auto-applying.
"""

import argparse
import json
from typing import List, Dict
from db import get_connection
from config import check_config
from cold_email_agent import process_contact, process_contacts_from_file, interactive_mode as email_interactive
from job_scraper import scrape_company, get_high_fit_jobs
from auto_applier import apply_to_jobs_sync, record_application_in_db
from utils import load_profile

def run_full_pipeline(
    companies: List[str],
    target_contacts: List[Dict] = None,
    min_fit_score: float = 0.7,
    dry_run: bool = False,
    auto_apply: bool = False
) -> Dict:
    """
    Run the full job agent pipeline:
    1. Send cold emails to target contacts
    2. Scrape jobs from target companies
    3. Apply to high-fit jobs (if auto_apply is True)
    
    Args:
        companies: List of companies to scrape jobs from
        target_contacts: List of contacts to email (optional)
        min_fit_score: Minimum fit score for job applications
        dry_run: If True, don't actually send emails or apply
        auto_apply: If True, automatically apply to high-fit jobs
    
    Returns:
        Dictionary with pipeline results
    """
    results = {
        "emails_sent": 0,
        "jobs_found": 0,
        "jobs_applied": 0,
        "errors": []
    }
    
    print("="*60)
    print("AI JOB AGENT - FULL PIPELINE")
    print("="*60)
    
    # Stage 1: Cold emails
    if target_contacts:
        print(f"\n📧 STAGE 1: COLD EMAILS ({len(target_contacts)} contacts)")
        print("-"*60)
        
        for contact in target_contacts:
            result = process_contact(
                name=contact.get('name'),
                company=contact.get('company'),
                domain=contact.get('domain'),
                title=contact.get('title'),
                custom_message=contact.get('custom_message'),
                dry_run=dry_run
            )
            
            if result.get('success'):
                results['emails_sent'] += 1
            else:
                results['errors'].append(f"Email failed for {contact.get('name')}: {result.get('reason')}")
    
    # Stage 2: Job scraping
    print(f"\n🔍 STAGE 2: JOB SCRAPING ({len(companies)} companies)")
    print("-"*60)
    
    all_jobs = []
    for company in companies:
        jobs = scrape_company(company)
        all_jobs.extend(jobs)
    
    results['jobs_found'] = len(all_jobs)
    
    # Stage 3: Auto-apply (if enabled)
    if auto_apply:
        print(f"\n🚀 STAGE 3: AUTO-APPLY (min fit score: {min_fit_score})")
        print("-"*60)
        
        high_fit_jobs = get_high_fit_jobs(min_fit_score)
        print(f"Found {len(high_fit_jobs)} jobs with fit score >= {min_fit_score}")
        
        if not dry_run:
            job_urls = [job['url'] for job in high_fit_jobs]
            apply_results = apply_to_jobs_sync(job_urls, headless=True)
            
            for i, result in enumerate(apply_results):
                if result.get('success'):
                    results['jobs_applied'] += 1
                    # Record in database
                    record_application_in_db(high_fit_jobs[i]['id'], "submitted")
                else:
                    results['errors'].append(f"Application failed for {high_fit_jobs[i]['url']}: {result.get('message')}")
        else:
            print("  🔍 DRY RUN - Would apply to the following jobs:")
            for job in high_fit_jobs:
                print(f"    - {job['title']} @ {job['company']} (fit: {job['fit_score']:.2f})")
    
    # Summary
    print(f"\n{'='*60}")
    print("PIPELINE SUMMARY")
    print(f"{'='*60}")
    print(f"Emails sent: {results['emails_sent']}")
    print(f"Jobs found: {results['jobs_found']}")
    print(f"Jobs applied: {results['jobs_applied']}")
    if results['errors']:
        print(f"Errors: {len(results['errors'])}")
        for error in results['errors']:
            print(f"  - {error}")
    print(f"{'='*60}")
    
    return results

def interactive_full_mode():
    """Interactive mode for the full pipeline."""
    print("=== AI Job Agent - Full Pipeline Interactive Mode ===")
    
    while True:
        print("\nOptions:")
        print("1. Run full pipeline")
        print("2. Cold email agent only")
        print("3. Job scraper only")
        print("4. Auto-apply to high-fit jobs")
        print("5. View statistics")
        print("6. Exit")
        
        choice = input("\nChoose an option (1-6): ").strip()
        
        if choice == "1":
            # Full pipeline
            companies_input = input("Enter companies (comma-separated): ").strip()
            companies = [c.strip() for c in companies_input.split(',')]
            
            contacts_file = input("Path to contacts JSON file (or press Enter to skip): ").strip()
            contacts = []
            if contacts_file:
                try:
                    with open(contacts_file, 'r') as f:
                        contacts = json.load(f)
                except Exception as e:
                    print(f"Error loading contacts: {e}")
            
            min_fit = float(input("Minimum fit score (default 0.7): ").strip() or "0.7")
            dry = input("Dry run? (y/n): ").strip().lower() == 'y'
            auto_apply = input("Auto-apply to jobs? (y/n): ").strip().lower() == 'y'
            
            run_full_pipeline(companies, contacts, min_fit, dry, auto_apply)
            
        elif choice == "2":
            # Cold email agent
            email_interactive()
            
        elif choice == "3":
            # Job scraper
            company = input("Enter company name: ").strip()
            jobs = scrape_company(company)
            print(f"\nFound {len(jobs)} jobs:")
            for job in jobs:
                print(f"  - {job['title']} @ {job['company']} (fit: {job.get('fit_score', 0):.2f})")
                
        elif choice == "4":
            # Auto-apply
            min_fit = float(input("Minimum fit score (default 0.7): ").strip() or "0.7")
            dry = input("Dry run? (y/n): ").strip().lower() == 'y'
            
            high_fit_jobs = get_high_fit_jobs(min_fit)
            print(f"Found {len(high_fit_jobs)} jobs with fit score >= {min_fit}")
            
            if not dry:
                job_urls = [job['url'] for job in high_fit_jobs]
                results = apply_to_jobs_sync(job_urls, headless=True)
                
                success_count = sum(1 for r in results if r.get('success'))
                print(f"Applied to {success_count}/{len(results)} jobs")
            else:
                print("Dry run - would apply to:")
                for job in high_fit_jobs:
                    print(f"  - {job['title']} @ {job['company']}")
                    
        elif choice == "5":
            # View statistics
            conn = get_connection()
            cursor = conn.cursor()
            
            print("\n📊 STATISTICS")
            print("-"*60)
            
            # Contacts
            cursor.execute("SELECT COUNT(*) FROM contacts")
            contacts_count = cursor.fetchone()[0]
            print(f"Total contacts: {contacts_count}")
            
            # Emails sent
            cursor.execute("SELECT COUNT(*) FROM emails_sent")
            emails_count = cursor.fetchone()[0]
            print(f"Emails sent: {emails_count}")
            
            # Jobs found
            cursor.execute("SELECT COUNT(*) FROM jobs")
            jobs_count = cursor.fetchone()[0]
            print(f"Jobs found: {jobs_count}")
            
            # Applications
            cursor.execute("SELECT COUNT(*) FROM applications")
            apps_count = cursor.fetchone()[0]
            print(f"Applications submitted: {apps_count}")
            
            # Recent activity
            print("\n📈 RECENT ACTIVITY")
            print("-"*60)
            
            cursor.execute("""
                SELECT 'Email' as type, c.name, c.company, es.sent_at
                FROM emails_sent es
                JOIN contacts c ON es.contact_id = c.id
                UNION ALL
                SELECT 'Application' as type, j.title, j.company, a.applied_at
                FROM applications a
                JOIN jobs j ON a.job_id = j.id
                ORDER BY 4 DESC
                LIMIT 10
            """)
            
            for row in cursor.fetchall():
                print(f"  {row[0]}: {row[1]} @ {row[2]} ({row[3]})")
            
            conn.close()
            
        elif choice == "6":
            print("Goodbye!")
            break
        else:
            print("Invalid choice")

def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="AI Job Agent - Full Pipeline")
    parser.add_argument('mode', choices=['interactive', 'pipeline', 'email', 'scrape', 'apply'],
                       help='Mode to run in')
    parser.add_argument('--companies', help='Comma-separated list of companies')
    parser.add_argument('--contacts', help='Path to contacts JSON file')
    parser.add_argument('--min-fit', type=float, default=0.7, help='Minimum fit score')
    parser.add_argument('--dry-run', action='store_true', help='Dry run (no actual actions)')
    parser.add_argument('--auto-apply', action='store_true', help='Auto-apply to jobs')
    
    args = parser.parse_args()
    
    # Check configuration
    check_config()
    
    if args.mode == 'interactive':
        interactive_full_mode()
    elif args.mode == 'pipeline':
        companies = [c.strip() for c in args.companies.split(',')] if args.companies else []
        contacts = []
        if args.contacts:
            with open(args.contacts, 'r') as f:
                contacts = json.load(f)
        
        run_full_pipeline(companies, contacts, args.min_fit, args.dry_run, args.auto_apply)
    elif args.mode == 'email':
        email_interactive()
    elif args.mode == 'scrape':
        if not args.companies:
            print("Error: --companies required for scrape mode")
            return
        companies = [c.strip() for c in args.companies.split(',')]
        for company in companies:
            scrape_company(company)
    elif args.mode == 'apply':
        high_fit_jobs = get_high_fit_jobs(args.min_fit)
        job_urls = [job['url'] for job in high_fit_jobs]
        results = apply_to_jobs_sync(job_urls, headless=not args.dry_run)
        
        for i, result in enumerate(results):
            if result.get('success'):
                record_application_in_db(high_fit_jobs[i]['id'], "submitted")

if __name__ == "__main__":
    main()