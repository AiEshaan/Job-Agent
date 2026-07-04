"""Tests for email sender."""
import pytest
from unittest.mock import patch, MagicMock
from email_sender import send_email, send_plain_email


def test_send_email_missing_credentials():
    with patch("email_sender.GMAIL_ADDRESS", None), \
         patch("email_sender.GMAIL_APP_PASSWORD", None):
        result = send_email("test@example.com", "Subject", "Body")
        assert result is False


def test_send_plain_email_missing_credentials():
    with patch("email_sender.GMAIL_ADDRESS", None), \
         patch("email_sender.GMAIL_APP_PASSWORD", None):
        result = send_plain_email("test@example.com", "Subject", "Body")
        assert result is False


def test_send_email_smtp_failure():
    with patch("email_sender.GMAIL_ADDRESS", "test@gmail.com"), \
         patch("email_sender.GMAIL_APP_PASSWORD", "password"), \
         patch("smtplib.SMTP") as mock_smtp:
        mock_smtp.side_effect = Exception("Connection refused")
        result = send_email("to@example.com", "Subject", "Body")
        assert result is False
