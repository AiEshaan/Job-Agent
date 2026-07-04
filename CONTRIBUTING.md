# Contributing to AI Job Agent

Thank you for your interest in contributing! This guide will help you get started.

## Getting Started

1. Fork the repository
2. Clone your fork
3. Create a feature branch: `git checkout -b feature/my-feature`
4. Make your changes
5. Run tests: `python -m pytest tests/ -v`
6. Commit your changes
7. Push to your fork and submit a pull request

## Development Setup

```bash
# Clone your fork
git clone https://github.com/yourusername/ai-job-agent.git
cd ai-job-agent

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install frontend dependencies
cd frontend && npm install && cd ..

# Copy .env template
cp .env.example .env

# Run tests
python -m pytest tests/ -v
```

## Code Style

### Python
- Follow PEP 8
- Use type hints where possible
- Keep functions focused and small
- Add docstrings for public functions

### TypeScript/React
- Use functional components with hooks
- Follow existing patterns in the codebase
- Use React Query for data fetching
- Use TailwindCSS for styling

## Project Architecture

- **`agents/`** — LangGraph nodes and graphs for AI workflows
- **`api/`** — FastAPI REST endpoints
- **`frontend/`** — React dashboard
- **`config.py`** — All configuration (env vars)
- **`llm.py`** — LLM router with fallback chains

## Testing

- Write tests for new features
- Ensure all existing tests pass
- Run `python -m pytest tests/ -v` before submitting

## Pull Request Guidelines

- Keep PRs focused on a single change
- Include a clear description of what changed and why
- Add tests for new functionality
- Update documentation if needed
- Ensure TypeScript compiles without errors
- Ensure all tests pass

## Reporting Issues

- Use GitHub Issues
- Include steps to reproduce
- Include expected vs actual behavior
- Include your environment (OS, Python version, Node version)

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
