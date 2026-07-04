"""Tests for cold email graph nodes."""
import pytest
from unittest.mock import patch, MagicMock


def test_cold_email_state_has_required_fields():
    from agents.state import ColdEmailState
    annotations = ColdEmailState.__annotations__
    required = [
        "contact_name", "contact_email", "company", "domain",
        "email_found", "already_emailed", "draft_subject", "draft_body",
        "approved", "sent", "error",
    ]
    for field in required:
        assert field in annotations, f"Missing field: {field}"


def test_cold_email_graph_builds():
    from agents.graphs import build_cold_email_graph
    graph = build_cold_email_graph()
    assert graph is not None


def test_auto_apply_graph_builds():
    from agents.graphs import build_auto_apply_graph
    graph = build_auto_apply_graph()
    assert graph is not None


def test_follow_up_graph_builds():
    from agents.graphs import build_follow_up_graph
    graph = build_follow_up_graph()
    assert graph is not None


def test_job_discovery_graph_builds():
    from agents.graphs import build_job_discovery_graph
    graph = build_job_discovery_graph()
    assert graph is not None


def test_graph_registry_complete():
    from agents.graphs import GRAPH_REGISTRY
    expected = {"job_discovery", "cold_email", "auto_apply", "follow_up"}
    assert set(GRAPH_REGISTRY.keys()) == expected
