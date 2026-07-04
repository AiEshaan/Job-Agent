"""
llm.py
------
Unified LLM interface with automatic model routing, fallback chains,
rate-limit handling, and specialized agents for each task role.

Every file in the project imports from here to talk to any LLM.
"""

import json
import re
import time
from typing import Any, Optional

import anthropic
from openai import OpenAI
import httpx

from config import (
    ANTHROPIC_API_KEY,
    CLAUDE_MODEL,
    LLM_INITIAL_BACKOFF,
    LLM_MAX_RETRIES,
    LLM_PROVIDER,
    LLM_TIMEOUT_CONNECT,
    LLM_TIMEOUT_READ,
    MODEL_CHAINS,
    OPENROUTER_API_KEY,
    OPENROUTER_BASE_URL,
    RATE_LIMITS,
)
from cache import check_rate_limit, get_rate_limit_remaining

# Configure clients
anthropic_client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY) if ANTHROPIC_API_KEY else None
openrouter_client = OpenAI(
    base_url=OPENROUTER_BASE_URL,
    api_key=OPENROUTER_API_KEY,
    timeout=httpx.Timeout(connect=LLM_TIMEOUT_CONNECT, read=LLM_TIMEOUT_READ, write=10, pool=10),
) if OPENROUTER_API_KEY else None

MAX_RETRIES = LLM_MAX_RETRIES
INITIAL_BACKOFF = LLM_INITIAL_BACKOFF


class ModelRouter:
    """
    Routes prompts to the best available model with automatic fallback.
    Tries primary model first, falls through fallback chain if rate limited.

    Usage:
        router = ModelRouter()
        response = router.route("coding", "Write a Python function...")
    """

    def __init__(self):
        self._fallback_cache = {}

    def route(self, role: str, prompt: str, system: str = None, max_tokens: int = 2000) -> str:
        """
        Route a prompt to the best model for the given role.
        Tries primary → fallback(s) → raises if all exhausted.
        """
        models = MODEL_CHAINS.get(role, [])
        if not models:
            models = MODEL_CHAINS.get("coding", [])

        last_error = None
        for model in models:
            # Check rate limit before trying
            limit = RATE_LIMITS.get(model, 20)
            remaining = get_rate_limit_remaining(model, limit)

            if remaining <= 0:
                print(f"  ⏳ Rate limit hit for {model}, trying fallback...")
                continue

            try:
                return self._call_model(model, prompt, system, max_tokens)
            except Exception as e:
                last_error = e
                print(f"  ⚠️  Model {model} failed: {e}")
                continue

        raise Exception(f"All models exhausted for role '{role}': {last_error}")

    def _call_model(self, model: str, prompt: str, system: str = None, max_tokens: int = 2000) -> str:
        """Call a specific model via OpenRouter with retry logic."""
        if not openrouter_client:
            raise Exception("OpenRouter client not configured")

        check_rate_limit(model, RATE_LIMITS.get(model, 20))

        messages = [{"role": "user", "content": prompt}]
        if system:
            messages.insert(0, {"role": "system", "content": system})

        for attempt in range(MAX_RETRIES):
            try:
                response = openrouter_client.chat.completions.create(
                    model=model,
                    messages=messages,
                    max_tokens=max_tokens,
                )
                content = response.choices[0].message.content
                if not content:
                    raise Exception("Empty response from model")
                return content
            except Exception as e:
                err_str = str(e).lower()
                retryable = (
                    "429" in err_str
                    or "rate limit" in err_str
                    or "timeout" in err_str
                    or "connection" in err_str
                    or "502" in err_str
                    or "503" in err_str
                    or "504" in err_str
                )
                if retryable and attempt < MAX_RETRIES - 1:
                    wait = INITIAL_BACKOFF * (2 ** attempt)
                    print(f"  ⚠️  Retryable error on {model} (attempt {attempt + 1}): {e}")
                    time.sleep(wait)
                    continue
                raise

        raise Exception(f"Max retries exhausted for {model}")

    def route_structured(self, role: str, prompt: str, output_schema: type = None, system: str = None) -> Any:
        """
        Route with structured JSON output parsing.
        Wraps route() with JSON extraction.
        """
        system_prompt = (system or "") + "\nRespond ONLY with valid JSON matching this schema."
        raw = self.route(role, prompt, system_prompt)
        return self._parse_json(raw)

    def _parse_json(self, text: str) -> dict:
        """Extract JSON from LLM response (handles thinking/reasoning models)."""
        # Try direct parse first
        try:
            return json.loads(text.strip())
        except json.JSONDecodeError:
            pass

        # Try extracting from markdown code block
        json_match = re.search(r'```(?:json)?\s*\n?(.*?)\n?```', text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(1).strip())
            except json.JSONDecodeError:
                pass

        # Find the FIRST complete JSON object in the response
        depth = 0
        start = -1
        for i, ch in enumerate(text):
            if ch == '{':
                if depth == 0:
                    start = i
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0 and start >= 0:
                    try:
                        return json.loads(text[start:i + 1])
                    except json.JSONDecodeError:
                        start = -1
                        continue

        raise ValueError(f"Could not parse JSON from response: {text[:300]}")


# Global router instance
_router: Optional[ModelRouter] = None


def get_router() -> ModelRouter:
    global _router
    if _router is None:
        _router = ModelRouter()
    return _router


# ============================================================
# Backward-compatible API
# ============================================================
def ask_llm(prompt: str, system: str = None, max_tokens: int = 1000, model: str = None) -> str:
    """
    Legacy function. Routes to the default model or specified model.
    """
    return ask_coding_agent(prompt, system, max_tokens)


def ask_claude(prompt: str, system: str = None, max_tokens: int = 1000) -> str:
    """Direct Claude call (only works with Anthropic API key)."""
    if not anthropic_client:
        raise Exception("Anthropic client not configured")
    kwargs = {
        "model": CLAUDE_MODEL,
        "max_tokens": max_tokens,
        "messages": [{"role": "user", "content": prompt}],
    }
    if system:
        kwargs["system"] = system
    response = anthropic_client.messages.create(**kwargs)
    return "".join(block.text for block in response.content if block.type == "text")


# ============================================================
# Specialized agent functions
# ============================================================
def ask_coding_agent(prompt: str, system: str = None, max_tokens: int = 2000) -> str:
    """Use coding-specialized model (Qwen3 Coder 480B)."""
    return get_router().route("coding", prompt, system, max_tokens)


def ask_resume_agent(prompt: str, system: str = None, max_tokens: int = 1500) -> str:
    """Use resume-specialized model (GPT-OSS 120B) for ATS/resume work."""
    return get_router().route("resume", prompt, system, max_tokens)


def ask_email_agent(prompt: str, system: str = None, max_tokens: int = 1000) -> str:
    """Use email-specialized model (GPT-OSS 120B) for cold emails."""
    return get_router().route("email", prompt, system, max_tokens)


def ask_reasoning_agent(prompt: str, system: str = None, max_tokens: int = 1500) -> str:
    """Use reasoning-specialized model (Qwen3 Next 80B) for planning."""
    return get_router().route("reasoning", prompt, system, max_tokens)


def ask_chat_agent(prompt: str, system: str = None, max_tokens: int = 1000) -> str:
    """Use chat-specialized model (Gemma 31B) for general conversation."""
    return get_router().route("chat", prompt, system, max_tokens)


def ask_vision_agent(prompt: str, image_data: str, max_tokens: int = 1000) -> str:
    """Use vision model (Nemotron) for image analysis."""
    if not openrouter_client:
        raise Exception("OpenRouter not configured for vision")
    model = MODEL_CHAINS.get("vision", [""])[0]
    if not model:
        raise Exception("No vision model configured")
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{image_data}"}},
            ],
        }
    ]
    response = openrouter_client.chat.completions.create(
        model=model,
        messages=messages,
        max_tokens=max_tokens,
    )
    return response.choices[0].message.content


# ============================================================
# Structured output helpers (for ATS scoring, etc.)
# ============================================================
def analyze_ats_score(job_description: str, resume_text: str) -> dict:
    """
    Analyze a resume against a job description for ATS compatibility.
    Returns structured dict with score, missing keywords, suggestions.
    """
    prompt = f"""Analyze this resume against the job description. Return JSON only.

Job Description:
{job_description[:2000]}

Resume:
{resume_text[:2000]}

Return this JSON structure:
{{
    "score": <0-100>,
    "missing_keywords": [<list of important keywords missing from resume>],
    "keyword_match_details": {{<keyword>: <present/absent>}},
    "suggestions": [<actionable improvement suggestions>]
}}"""
    return get_router().route_structured("resume", prompt)


def generate_cover_letter(job_description: str, profile: dict, company_research: str = "") -> str:
    """Generate a personalized cover letter (not template-based)."""
    system = "You write personalized, non-template cover letters that connect the candidate's experience to the specific role."
    prompt = f"""Write a personalized cover letter for this job:

Job Description:
{job_description[:1500]}

Candidate Profile:
- Name: {profile.get('name')}
- Skills: {', '.join(profile.get('skills', []))}
- Experience: {json.dumps(profile.get('experience', []), indent=2)[:500]}

{ 'Company Research: ' + company_research[:500] if company_research else '' }

Write a compelling cover letter that is clearly not a template."""
    return get_router().route("email", prompt, system)


if __name__ == "__main__":
    router = get_router()
    print(f"ModelRouter ready with roles: {list(MODEL_CHAINS.keys())}")
    print(f"Default coding model: {MODEL_CHAINS.get('coding', ['unknown'])[0]}")
