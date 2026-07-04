# AI Job Agent - Complete Usage Guide

This is the complete AI Job Agent with all 5 stages implemented. Here's how to use each component.

## Setup

### 1. Install Dependencies
```bash
# Already done if you followed Stage 1 setup
pip install -r requirements.txt
```

### 2. Configure Environment
Edit `.env` file with your credentials:

**Choose your LLM provider:**
- `LLM_PROVIDER` - Set to "anthropic" (paid, reliable) or "openrouter" (free tier available)
- `ANTHROPIC_API_KEY` - Required if using Anthropic (get from https://console.anthropic.com/settings/keys)
- `OPENROUTER_API_KEY` - Required if using OpenRouter (get free key at https://openrouter.ai/keys)
- `OPENROUTER_MODEL` - OpenRouter model to use (default: free Llama 3.3 70B)

**To switch to free OpenRouter mode:**
1. Get a free key at https://openrouter.ai/keys
2. In your `.env`, set:
   ```
   LLM_PROVIDER=openrouter
   OPENROUTER_API_KEY=your_key_here
   OPENROUTER_MODEL=meta-llama/llama-3.3-70b-instruct:free
   ```
3. Run `pip install -r requirements.txt` to ensure `openai` package is installed
4. Test with `python llm.py` - it should say "Using provider: OPENROUTER"

**Other credentials:**
- `GMAIL_ADDRESS` and `GMAIL_APP_PASSWORD` - Required for email sending
- `HUNTER_API_KEY` - Optional, for email finding (25 free lookups/month)

### 3. Configure Your Profile
Edit `data/profile.json` with your:
- Name, email, phone, location
- LinkedIn and GitHub profiles
- Target roles and locations
- Skills, experience, education, projects

## Stage 2: Cold Email Agent

### Interactive Mode
```bash
python cold_email_agent.py interactive
```

### Process Contacts from File
```bash
# Dry run (test without sending)
python cold_email_agent.py file data/contacts_example.json --dry-run

# Actually send emails
python cold_email_agent.py file data/contacts_example.json
```

### Individual Components
```bash
# Find emails
python email_finder.py google.com John Doe

# Draft an email
python email_drafter.py "John Doe" "Google" "Engineering Manager"

# Send a test email
python email_sender.py test@example.com "Test Subject" "Test body"
```

## Stage 3: Job Scraper

### Scrape Jobs from a Company
```bash
# Try all platforms
python job_scraper.py google

# Try specific platforms
python job_scraper.py google greenhouse lever
```

### Get High-Fit Jobs from Database
```python
from job_scraper import get_high_fit_jobs

# Get jobs with fit score >= 0.7
jobs = get_high_fit_jobs(0.7)
for job in jobs:
    print(f"{job['title']} @ {job['company']} (fit: {job['fit_score']:.2f})")
```

## Stage 4: Auto-Apply

### Apply to a Single Job
```bash
# Headless mode (default)
python auto_applier.py https://boards.greenhouse.io/google/jobs/12345

# Show browser (for debugging)
python auto_applier.py https://boards.greenhouse.io/google/jobs/12345 --no-headless
```

### Apply to Multiple Jobs
```python
from auto_applier import apply_to_jobs_sync

job_urls = [
    "https://boards.greenhouse.io/google/jobs/12345",
    "https://jobs.lever.co/microsoft/67890"
]

results = apply_to_jobs_sync(job_urls, headless=True)
for result in results:
    print(f"Success: {result['success']}, Message: {result['message']}")
```

## Stage 5: Full Orchestration

### Interactive Mode (Recommended)
```bash
python main.py interactive
```

This gives you a menu-driven interface to:
1. Run the full pipeline
2. Use cold email agent only
3. Use job scraper only
4. Auto-apply to high-fit jobs
5. View statistics
6. Exit

### Command Line Pipeline
```bash
# Run full pipeline
python main.py pipeline \
  --companies google,microsoft,amazon \
  --contacts data/contacts_example.json \
  --min-fit 0.7 \
  --auto-apply

# Dry run (test without sending emails or applying)
python main.py pipeline \
  --companies google \
  --min-fit 0.7 \
  --dry-run
```

### Individual Modes
```bash
# Email agent only
python main.py email

# Job scraper only
python main.py scrape --companies google,microsoft

# Auto-apply only
python main.py apply --min-fit 0.7
```

## Database Management

### View Database Contents
```bash
# Run SQLite directly
sqlite3 data/agent.db

# Then run queries like:
# SELECT * FROM contacts;
# SELECT * FROM emails_sent;
# SELECT * FROM jobs;
# SELECT * FROM applications;
```

### Reset Database
```bash
# Delete the database file and reinitialize
rm data/agent.db
python db.py
```

## Tips and Best Practices

### 1. Choose the Right LLM Provider
- **Anthropic (Claude)**: Paid but reliable, no rate limits for paying customers
- **OpenRouter**: Free tier available but rate-limited (~20 requests/minute, ~50/day for free models)
- The system includes automatic retry logic with exponential backoff for rate limit errors
- For heavy batch operations (e.g., scraping hundreds of jobs), consider using Anthropic

### 2. Start with Dry Runs
Always use `--dry-run` flags first to test your setup before actually sending emails or applying to jobs.

### 2. Check Fit Scores
Review the fit scores calculated by the job scraper before auto-applying. Adjust your profile if scores are too low.

### 3. Monitor Email Sending
The cold email agent tracks all sent emails in the database to avoid duplicates. Check this before running large campaigns.

### 4. Customize Cover Letters
The auto-applier generates cover letters using Claude. You can customize the system prompt in `auto_applier.py` to match your style.

### 5. Handle CAPTCHAs
Some job sites use CAPTCHAs. The auto-applier may fail on these sites. Use `--no-headless` mode to see what's happening.

### 6. Rate Limiting
Be respectful when scraping and sending emails. The system doesn't have built-in rate limiting, so use responsibly.

## Troubleshooting

### Claude API Errors
- Check your `ANTHROPIC_API_KEY` in `.env`
- Ensure you have credits in your Anthropic account
- The model name in `config.py` might need updating

### OpenRouter Rate Limiting
- Free tier has rate limits (~20 requests/minute, ~50/day)
- The system automatically retries with exponential backoff (up to 5 retries)
- For heavy operations, consider upgrading to paid OpenRouter or switch to Anthropic
- Check `OPENROUTER_MODEL` in `.env` - ensure you're using a model you have access to
- Ensure you have credits in your Anthropic account
- The model name in `config.py` might need updating

### Gmail Sending Errors
- Ensure 2FA is enabled on your Google account
- Create an App Password at https://myaccount.google.com/apppasswords
- Use the App Password, not your regular password

### Browser Automation Errors
- Ensure Playwright browsers are installed: `python -m playwright install chromium`
- Use `--no-headless` flag to see what's happening
- Some sites may have changed their HTML structure

### Hunter.io API Errors
- Sign up at https://hunter.io/users/sign_up for free tier
- Add your API key to `.env`
- Free tier has 25 lookups/month

## Project Structure

```
ai-job-agent/
├── config.py              # Configuration and secrets
├── db.py                  # Database setup
├── llm.py                 # Claude AI interface
├── email_finder.py        # Email finding (Hunter.io)
├── email_sender.py        # Email sending (Gmail SMTP)
├── email_drafter.py       # Email drafting (Claude)
├── cold_email_agent.py    # Stage 2 orchestrator
├── job_scraper.py         # Stage 3 job scraper
├── auto_applier.py        # Stage 4 browser automation
├── main.py                # Stage 5 full orchestrator
├── requirements.txt       # Python dependencies
├── .env                   # Your secrets (create from .env.example)
├── .env.example           # Template for .env
├── data/
│   ├── agent.db           # SQLite database (created automatically)
│   ├── profile.json       # Your profile (create from profile.json.example)
│   ├── profile.json.example
│   └── contacts_example.json
└── USAGE_GUIDE.md         # This file
```

## Next Steps

1. **Configure your profile** - Edit `data/profile.json` with your actual information
2. **Test individual components** - Try the email drafter, job scraper, etc.
3. **Run a dry run** - Test the full pipeline with `--dry-run`
4. **Start small** - Begin with 1-2 contacts and 1-2 companies
5. **Scale up** - Gradually increase as you get comfortable with the system

## Safety and Ethics

- Always review generated emails before sending
- Don't spam - target relevant companies and roles
- Respect website terms of service when scraping
- Be transparent in your communications
- Keep your API keys secure (never commit `.env`)

## Support

For issues or questions:
1. Check the troubleshooting section above
2. Review the error messages carefully
3. Test components individually before running the full pipeline
4. Use `--no-headless` mode to debug browser automation issues