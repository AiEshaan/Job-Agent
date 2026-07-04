"""
email_sender.py
---------------
Sends emails via Gmail using SMTP with retry logic.
This is part of Stage 2: Cold email agent.
"""

import smtplib
import time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional
from config import GMAIL_ADDRESS, GMAIL_APP_PASSWORD, SMTP_HOST, SMTP_PORT, SMTP_TIMEOUT

MAX_RETRIES = 3
INITIAL_BACKOFF = 2


def _is_html(text: str) -> bool:
    """Detect if content is HTML by checking for common HTML tags."""
    lower = text.lower().strip()
    return lower.startswith("<!doctype") or lower.startswith("<html") or "<p>" in lower or "<br" in lower


def send_email(
    to_email: str,
    subject: str,
    body: str,
    from_email: Optional[str] = None,
    from_password: Optional[str] = None,
) -> bool:
    """
    Send an email via Gmail SMTP with retry logic.
    Automatically detects HTML vs plain text content.
    """
    from_email = from_email or GMAIL_ADDRESS
    from_password = from_password or GMAIL_APP_PASSWORD

    if not from_email or not from_password:
        print("⚠️  Gmail credentials not set in .env")
        return False

    for attempt in range(MAX_RETRIES):
        try:
            msg = MIMEMultipart()
            msg["From"] = from_email
            msg["To"] = to_email
            msg["Subject"] = subject

            content_type = "html" if _is_html(body) else "plain"
            msg.attach(MIMEText(body, content_type))

            server = smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=SMTP_TIMEOUT)
            server.starttls()
            server.login(from_email, from_password)
            server.send_message(msg)
            server.quit()

            print(f"✅ Email sent to {to_email}")
            return True

        except smtplib.SMTPServerDisconnected as e:
            wait = INITIAL_BACKOFF * (2 ** attempt)
            print(f"⚠️  SMTP disconnected (attempt {attempt + 1}/{MAX_RETRIES}), retrying in {wait}s: {e}")
            time.sleep(wait)
        except smtplib.SMTPResponseException as e:
            if e.smtp_code in (421, 451, 452) or "try again" in str(e).lower():
                wait = INITIAL_BACKOFF * (2 ** attempt)
                print(f"⚠️  SMTP temporary failure {e.smtp_code} (attempt {attempt + 1}/{MAX_RETRIES}), retrying in {wait}s")
                time.sleep(wait)
            else:
                print(f"❌ SMTP error {e.smtp_code}: {e.smtp_error}")
                return False
        except Exception as e:
            wait = INITIAL_BACKOFF * (2 ** attempt)
            print(f"⚠️  Email send failed (attempt {attempt + 1}/{MAX_RETRIES}), retrying in {wait}s: {e}")
            time.sleep(wait)

    print(f"❌ Failed to send email to {to_email} after {MAX_RETRIES} attempts")
    return False


def send_plain_email(
    to_email: str,
    subject: str,
    body: str,
    from_email: Optional[str] = None,
    from_password: Optional[str] = None,
) -> bool:
    """Send a plain text email via Gmail SMTP with retry logic."""
    from_email = from_email or GMAIL_ADDRESS
    from_password = from_password or GMAIL_APP_PASSWORD

    if not from_email or not from_password:
        print("⚠️  Gmail credentials not set in .env")
        return False

    for attempt in range(MAX_RETRIES):
        try:
            msg = MIMEText(body, "plain")
            msg["From"] = from_email
            msg["To"] = to_email
            msg["Subject"] = subject

            server = smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=SMTP_TIMEOUT)
            server.starttls()
            server.login(from_email, from_password)
            server.send_message(msg)
            server.quit()

            print(f"✅ Email sent to {to_email}")
            return True

        except smtplib.SMTPServerDisconnected as e:
            wait = INITIAL_BACKOFF * (2 ** attempt)
            print(f"⚠️  SMTP disconnected (attempt {attempt + 1}/{MAX_RETRIES}), retrying in {wait}s: {e}")
            time.sleep(wait)
        except smtplib.SMTPResponseException as e:
            if e.smtp_code in (421, 451, 452) or "try again" in str(e).lower():
                wait = INITIAL_BACKOFF * (2 ** attempt)
                print(f"⚠️  SMTP temporary failure {e.smtp_code} (attempt {attempt + 1}/{MAX_RETRIES}), retrying in {wait}s")
                time.sleep(wait)
            else:
                print(f"❌ SMTP error {e.smtp_code}: {e.smtp_error}")
                return False
        except Exception as e:
            wait = INITIAL_BACKOFF * (2 ** attempt)
            print(f"⚠️  Email send failed (attempt {attempt + 1}/{MAX_RETRIES}), retrying in {wait}s: {e}")
            time.sleep(wait)

    print(f"❌ Failed to send email to {to_email} after {MAX_RETRIES} attempts")
    return False


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python email_sender.py <to_email> [subject] [body]")
        sys.exit(1)

    to_email = sys.argv[1]
    subject = sys.argv[2] if len(sys.argv) > 2 else "Test Subject"
    body = sys.argv[3] if len(sys.argv) > 3 else "This is a test email from the AI Job Agent."

    print(f"Sending test email to {to_email}...")
    success = send_plain_email(to_email, subject, body)
    print("✅ Test email sent successfully" if success else "❌ Failed to send test email")
