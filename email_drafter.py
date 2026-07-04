"""
email_drafter.py
----------------
Uses Claude to draft personalized cold emails based on contact info and user profile.
This is part of Stage 2: Cold email agent.
"""

import json
from llm import ask_email_agent
from utils import load_profile as db_load_profile


def draft_cold_email(
    contact_name: str,
    contact_company: str,
    contact_title: str = None,
    custom_message: str = None,
    user_id: int = 1
) -> dict:
    """
    Draft a personalized cold email using LLM.
    
    Args:
        contact_name: Name of the person you're emailing
        contact_company: Company they work at
        contact_title: Their job title (optional)
        custom_message: Any specific message to include (optional)
    
    Returns:
        Dict with 'subject' and 'body' keys
    """
    profile = db_load_profile(user_id)
    
    system_prompt = """You are an expert at writing professional, personalized cold emails.
Your emails are:
- Concise (under 200 words)
- Personalized to the recipient
- Professional but not overly formal
- Clear about the purpose
- Include a specific call to action

You MUST return valid JSON with exactly these two keys:
{"subject": "your subject line", "body": "your email body as plain text"}
No other text, no markdown, just the JSON object."""

    prompt = f"""Write a cold email to {contact_name} at {contact_company}"""
    
    if contact_title:
        prompt += f" (title: {contact_title})"
    
    prompt += f"""

My background:
- Name: {profile.get('name', 'Your Name')}
- Current role: Looking for {', '.join(profile.get('target_roles', ['Software Engineer']))}
- Skills: {', '.join(profile.get('skills', [])[:10])}
- Location: {profile.get('location', 'Remote')}
- Summary: {profile.get('summary', '')[:300]}

I'm interested in opportunities at {contact_company}."""

    if custom_message:
        prompt += f"\n\nSpecific message to include: {custom_message}"
    
    prompt += """

Return a JSON object with "subject" and "body" keys.
Subject should be compelling and specific to {company}.
Body should be under 200 words, professional, and include a call to action."""

    response = ask_email_agent(prompt, system=system_prompt, max_tokens=600)
    
    try:
        result = json.loads(response)
        return {"subject": result["subject"], "body": result["body"]}
    except (json.JSONDecodeError, KeyError):
        # Fallback: try to extract subject and body from response text
        lines = response.strip().split("\n")
        subject = None
        body_lines = []
        
        for line in lines:
            if line.strip().startswith('"subject"') or line.strip().startswith("'subject'"):
                # Extract subject from JSON-like line
                parts = line.split(":", 1)
                if len(parts) > 1:
                    subject = parts[1].strip().strip('"\',')
            elif line.strip().startswith('"body"') or line.strip().startswith("'body'"):
                continue
            elif subject is not None:
                body_lines.append(line)
        
        if not subject:
            # Generate a more compelling fallback subject
            subject = f"Exploring opportunities at {contact_company}"
        
        body = "\n".join(body_lines).strip() if body_lines else response
        
        return {"subject": subject, "body": body}

def draft_follow_up_email(
    contact_name: str,
    previous_email_subject: str,
    days_since_last_email: int = 7
) -> str:
    """
    Draft a follow-up email using Claude.
    
    Args:
        contact_name: Name of the person
        previous_email_subject: Subject of the previous email
        days_since_last_email: Days since the last email (default 7)
    
    Returns:
        Drafted follow-up email as HTML string
    """
    system_prompt = """You are an expert at writing professional follow-up emails.
Your follow-ups are:
- Polite and respectful
- Brief (under 100 words)
- Reference the previous email
- Include a gentle call to action"""

    prompt = f"""Write a follow-up email to {contact_name}.

I sent them an email about {days_since_last_email} days ago with the subject: "{previous_email_subject}"
They haven't responded yet.

Write a polite follow-up that:
1. References the previous email
2. Is brief and professional
3. Asks if they're still interested
4. Includes a call to action

Format as HTML with proper paragraphs."""

    return ask_email_agent(prompt, system=system_prompt, max_tokens=300)

def draft_thank_you_email(
    contact_name: str,
    conversation_topic: str,
    next_action: str = None
) -> str:
    """
    Draft a thank you email after a conversation.
    
    Args:
        contact_name: Name of the person
        conversation_topic: What you discussed
        next_action: Next steps (optional)
    
    Returns:
        Drafted thank you email as HTML string
    """
    system_prompt = """You are an expert at writing professional thank you emails.
Your thank you emails are:
- Sincere and specific
- Reference what was discussed
- Outline next steps if applicable
- Professional and concise"""

    prompt = f"""Write a thank you email to {contact_name}.

We discussed: {conversation_topic}"""

    if next_action:
        prompt += f"\n\nNext steps: {next_action}"
    
    prompt += """

Write a sincere thank you email that:
1. Thanks them for their time
2. References what we discussed
3. Mentions next steps if applicable
4. Is professional and concise

Format as HTML with proper paragraphs."""

    return ask_email_agent(prompt, system=system_prompt, max_tokens=300)


if __name__ == "__main__":
    # Test the email drafter
    import sys
    
    if len(sys.argv) < 3:
        print("Usage: python email_drafter.py <name> <company> [title] [custom_message]")
        print("Example: python email_drafter.py 'John Doe' 'Google' 'Engineering Manager'")
        sys.exit(1)
    
    name = sys.argv[1]
    company = sys.argv[2]
    title = sys.argv[3] if len(sys.argv) > 3 else None
    custom_message = sys.argv[4] if len(sys.argv) > 4 else None
    
    print(f"Drafting cold email to {name} at {company}...")
    email = draft_cold_email(name, company, title, custom_message)
    
    print("\n" + "="*50)
    print("DRAFTED EMAIL:")
    print("="*50)
    print(email)
    print("="*50)