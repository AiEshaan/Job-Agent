# AI Job Agent

An open-source, AI-powered career automation platform that helps you find jobs, score resumes, draft cold emails, and auto-apply — all with human-in-the-loop approval.

## Features

- **Job Discovery** — Scrape jobs from Greenhouse and Lever, calculate fit scores using AI
- **ATS Scorer** — Analyze your resume against job descriptions for ATS compatibility
- **Cold Email Agent** — Draft personalized cold emails to recruiters and hiring managers
- **Follow-Up Agent** — Automatically follow up on unanswered applications
- **Auto-Apply** — Apply to jobs with AI-generated cover letters (with approval)
- **Multi-Resume Selection** — Automatically pick the best resume for each job
- **Recruiter Finder** — Find recruiter emails using Hunter.io

## Tech Stack

- **Backend**: Python 3.13, FastAPI, LangGraph, SQLite/PostgreSQL
- **Frontend**: React 18, TypeScript, Vite, TailwindCSS, React Query
- **AI**: OpenRouter (free tier models) with fallback chains
- **Browser Automation**: Playwright

## Quick Start

### 1. Clone and install

```bash
git clone https://github.com/yourusername/ai-job-agent.git
cd ai-job-agent
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env and add your API keys
```

**Required:**
- `OPENROUTER_API_KEY` — Get free at [openrouter.ai/keys](https://openrouter.ai/keys)

**Optional:**
- `GMAIL_ADDRESS` + `GMAIL_APP_PASSWORD` — For sending cold emails
- `HUNTER_API_KEY` — For finding recruiter emails (25 free/month)

### 3. Start the server

```bash
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000
```

### 4. Open the dashboard

Visit [http://localhost:5173](http://localhost:5173) (frontend dev server)

Or use the API docs at [http://localhost:8000/docs](http://localhost:8000/docs)

## Docker

```bash
docker-compose up
```

This starts:
- PostgreSQL database
- pgAdmin (optional)
- FastAPI server

## API Authentication

All endpoints require a Bearer token. Use your OpenRouter API key:

```
Authorization: Bearer sk-or-v1-your-key-here
```

Set `REQUIRE_AUTH=false` in `.env` to disable auth for development.

## Multi-Resume Support

Place your resume PDFs in `data/resumes/` and create a `data/resumes.json` manifest:

```json
[
  {
    "role": "Software Engineer",
    "filename": "resume_swe.pdf",
    "keywords": ["python", "react", "aws"]
  },
  {
    "role": "Data Scientist",
    "filename": "resume_ds.pdf",
    "keywords": ["python", "machine learning", "tensorflow"]
  }
]
```

The agent will automatically pick the best resume for each job using AI matching.

## Project Structure

```
ai-job-agent/
├── api/                  # FastAPI REST API
│   ├── routers/          # API endpoints
│   └── main.py           # App entry point
├── agents/               # LangGraph agent nodes
│   ├── graphs.py         # Graph definitions
│   ├── nodes.py          # Node functions
│   └── runner.py         # Graph executor
├── data/                 # Local data (gitignored)
│   ├── resumes/          # Your resume PDFs
│   └── resumes.json      # Resume manifest
├── frontend/             # React dashboard
│   ├── src/pages/        # Page components
│   └── src/api/          # API client
├── config.py             # All configuration
├── llm.py                # LLM router with fallbacks
├── email_sender.py       # SMTP email sender
├── job_scraper.py        # Job board scrapers
├── auto_applier.py       # Browser auto-apply
└── resume_selector.py    # AI resume matching
```

## Configuration

All settings are configurable via environment variables. See `.env.example` for the full list.

| Variable | Default | Description |
|----------|---------|-------------|
| `LLM_PROVIDER` | `openrouter` | LLM provider (`anthropic` or `openrouter`) |
| `OPENROUTER_API_KEY` | — | Your OpenRouter API key |
| `SMTP_HOST` | `smtp.gmail.com` | SMTP server host |
| `SMTP_PORT` | `587` | SMTP server port |
| `AUTO_APPLY_DRY_RUN` | `false` | Set to `true` to preview without applying |
| `REQUIRE_AUTH` | `true` | Set to `false` to disable API auth |
| `RESUME_TRUNCATE_CHARS` | `10000` | Max characters sent to LLM for analysis |

## Development

### Run tests

```bash
python -m pytest tests/ -v
```

### Run smoke test

```bash
python scripts/smoke_test.py
```

### TypeScript check

```bash
cd frontend && npx tsc --noEmit
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## License

MIT
