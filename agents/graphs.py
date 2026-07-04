"""
agents/graphs.py
----------------
LangGraph StateGraph definitions for each agent workflow.
Uses interrupt() for human-in-the-loop approval.
"""

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from agents.state import (
    JobDiscoveryState,
    ColdEmailState,
    AutoApplyState,
    FollowUpState,
)
from agents.nodes import (
    scrape_next_company,
    decide_next_company,
    find_email_address,
    verify_email_address,
    check_duplicate,
    draft_email,
    record_and_send,
    fetch_high_fit_jobs,
    generate_cover_letter,
    apply_to_next_job,
    decide_apply_next,
    find_stale_applications,
    generate_followup,
    send_followup,
    decide_next_stale,
)


def build_job_discovery_graph(checkpointer=None):
    """Graph: scrape companies → score → store → repeat."""
    graph = StateGraph(JobDiscoveryState)

    graph.add_node("scrape", scrape_next_company)
    graph.add_edge(START, "scrape")
    graph.add_conditional_edges("scrape", decide_next_company, {
        "continue": "scrape",
        "done": END,
    })

    return graph.compile(checkpointer=checkpointer)


def build_cold_email_graph(checkpointer=None):
    """Graph: find email → verify → check duplicate → draft → human approval → send."""
    graph = StateGraph(ColdEmailState)

    graph.add_node("find_email", find_email_address)
    graph.add_node("verify_email", verify_email_address)
    graph.add_node("check_duplicate", check_duplicate)
    graph.add_node("draft", draft_email)
    graph.add_node("send", record_and_send)

    graph.add_conditional_edges(
        START,
        lambda s: "check_duplicate" if s.get("email_found") else "find_email",
        {"find_email": "find_email", "check_duplicate": "check_duplicate"},
    )
    graph.add_conditional_edges(
        "find_email",
        lambda s: "verify_email" if s.get("email_found") else END,
        {"verify_email": "verify_email", END: END},
    )
    graph.add_conditional_edges(
        "verify_email",
        lambda s: "check_duplicate" if s.get("email_verified") else END,
        {"check_duplicate": "check_duplicate", END: END},
    )
    graph.add_conditional_edges(
        "check_duplicate",
        lambda s: "draft" if not s.get("already_emailed") else END,
        {"draft": "draft", END: END},
    )

    graph.add_node("approve", lambda s: s)

    graph.add_edge("draft", "approve")
    graph.add_conditional_edges(
        "approve",
        lambda s: "send" if s.get("approved") else END,
        {"send": "send", END: END},
    )
    graph.add_edge("send", END)

    return graph.compile(interrupt_before=["approve"], checkpointer=checkpointer or MemorySaver())


def build_auto_apply_graph(checkpointer=None):
    """Graph: fetch jobs → generate cover letter → human approval → apply → loop per job."""
    graph = StateGraph(AutoApplyState)

    graph.add_node("fetch_jobs", fetch_high_fit_jobs)
    graph.add_node("generate_letter", generate_cover_letter)
    graph.add_node("apply", apply_to_next_job)
    graph.add_node("approve", lambda s: s)

    graph.add_edge(START, "fetch_jobs")
    graph.add_edge("fetch_jobs", "generate_letter")
    graph.add_edge("generate_letter", "approve")

    graph.add_conditional_edges(
        "approve",
        lambda s: "apply" if s.get("approved") else END,
        {"apply": "apply", END: END},
    )

    graph.add_conditional_edges(
        "apply",
        decide_apply_next,
        {"continue": "generate_letter", "done": END},
    )

    return graph.compile(interrupt_before=["approve"], checkpointer=checkpointer or MemorySaver())


def build_follow_up_graph(checkpointer=None):
    """Graph: find stale → draft followup → human approval → send → loop through all."""
    graph = StateGraph(FollowUpState)

    graph.add_node("find_stale", find_stale_applications)
    graph.add_node("draft_followup", generate_followup)
    graph.add_node("send", send_followup)
    graph.add_node("approve", lambda s: s)

    graph.add_edge(START, "find_stale")
    graph.add_conditional_edges(
        "find_stale",
        lambda s: "draft_followup" if s.get("stale_applications") else END,
        {"draft_followup": "draft_followup", END: END},
    )
    graph.add_edge("draft_followup", "approve")

    graph.add_conditional_edges(
        "approve",
        lambda s: "send" if s.get("approved") else END,
        {"send": "send", END: END},
    )

    graph.add_conditional_edges(
        "send",
        decide_next_stale,
        {"continue": "draft_followup", "done": END},
    )

    return graph.compile(interrupt_before=["approve"], checkpointer=checkpointer or MemorySaver())


# Registry of available graphs
GRAPH_REGISTRY = {
    "job_discovery": build_job_discovery_graph,
    "cold_email": build_cold_email_graph,
    "auto_apply": build_auto_apply_graph,
    "follow_up": build_follow_up_graph,
}


def get_graph(name: str, checkpointer=None):
    builder = GRAPH_REGISTRY.get(name)
    if not builder:
        raise ValueError(f"Unknown graph: {name}. Available: {list(GRAPH_REGISTRY.keys())}")
    return builder(checkpointer=checkpointer)
