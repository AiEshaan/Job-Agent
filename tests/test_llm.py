"""Tests for LLM router."""
import pytest
from unittest.mock import patch, MagicMock
from llm import (
    ModelRouter,
    get_router,
    ask_coding_agent,
    ask_resume_agent,
    ask_email_agent,
    ask_reasoning_agent,
    ask_chat_agent,
    ask_vision_agent,
    analyze_ats_score,
    generate_cover_letter,
)


def test_router_initialization():
    router = ModelRouter()
    assert router is not None


def test_router_singleton():
    r1 = get_router()
    r2 = get_router()
    assert r1 is r2


def test_router_no_models_raises():
    router = ModelRouter()
    with patch("llm.MODEL_CHAINS", {}):
        with pytest.raises(Exception, match="All models exhausted"):
            router.route("nonexistent_role", "test prompt")


@patch("llm.openrouter_client")
def test_router_route_success(mock_client):
    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content="Mocked coding response"))]
    mock_client.chat.completions.create.return_value = mock_response

    router = ModelRouter()
    res = router.route("coding", "test prompt")
    assert res == "Mocked coding response"
    mock_client.chat.completions.create.assert_called_once()


@patch("llm.openrouter_client")
@patch("llm.get_rate_limit_remaining")
def test_router_route_rate_limiting_fallback(mock_get_remaining, mock_client):
    # Mock first model to be rate limited (0 remaining) and fallback to have 10 remaining
    mock_get_remaining.side_effect = lambda model, limit: 0 if "qwen" in model.lower() else 10
    
    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content="Fallback response"))]
    mock_client.chat.completions.create.return_value = mock_response

    router = ModelRouter()
    res = router.route("coding", "test prompt")
    assert res == "Fallback response"


@patch("llm.openrouter_client")
def test_router_route_structured_success(mock_client):
    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content='{"score": 85, "suggestions": []}'))]
    mock_client.chat.completions.create.return_value = mock_response

    router = ModelRouter()
    res = router.route_structured("coding", "test prompt")
    assert res == {"score": 85, "suggestions": []}


@patch("llm.openrouter_client")
def test_specialized_agents(mock_client):
    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content="Agent output"))]
    mock_client.chat.completions.create.return_value = mock_response

    assert ask_coding_agent("test") == "Agent output"
    assert ask_resume_agent("test") == "Agent output"
    assert ask_email_agent("test") == "Agent output"
    assert ask_reasoning_agent("test") == "Agent output"
    assert ask_chat_agent("test") == "Agent output"


@patch("llm.openrouter_client")
def test_ask_vision_agent(mock_client):
    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content="Vision output"))]
    mock_client.chat.completions.create.return_value = mock_response

    res = ask_vision_agent("test prompt", "base64_image_data")
    assert res == "Vision output"


@patch("llm.openrouter_client")
def test_analyze_ats_score(mock_client):
    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content='{"score": 90, "missing_keywords": ["python"], "keyword_match_details": {}, "suggestions": []}'))]
    mock_client.chat.completions.create.return_value = mock_response

    res = analyze_ats_score("job desc", "resume text")
    assert res["score"] == 90
    assert "python" in res["missing_keywords"]


@patch("llm.openrouter_client")
def test_generate_cover_letter(mock_client):
    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content="Cover letter text"))]
    mock_client.chat.completions.create.return_value = mock_response

    res = generate_cover_letter("job desc", {"name": "John", "skills": [], "experience": []})
    assert res == "Cover letter text"
