"""
agents/runner.py
----------------
Graph execution runner with human-in-the-loop support.
Handles state management, approval queues, and persistence.
Uses SqliteSaver for persistent checkpoints (survives server restarts).
"""

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Optional
from langgraph.checkpoint.sqlite import SqliteSaver

from agents.graphs import get_graph, GRAPH_REGISTRY
from agents.state import (
    JobDiscoveryState,
    ColdEmailState,
    AutoApplyState,
    FollowUpState,
)
from db import get_sqlite_connection
from config import DB_PATH

# Graphs that pause for human approval (defined in graphs.py with interrupt_before)
APPROVAL_GRAPHS = {"cold_email", "auto_apply", "follow_up"}

# In-memory store for active graph objects (needed for LangGraph resume).
# Run metadata and checkpoints are persisted to SQLite.
_active_runs: dict = {}

# Global SqliteSaver instance (persists across requests)
_checkpointer: Optional[SqliteSaver] = None


def _get_checkpointer() -> SqliteSaver:
    """Get or create the global SQLite checkpointer."""
    global _checkpointer
    if _checkpointer is None:
        checkpoint_path = str(DB_PATH).replace(".db", "_checkpoints.db")
        conn = sqlite3.connect(checkpoint_path, check_same_thread=False)
        _checkpointer = SqliteSaver(conn)
    return _checkpointer


def _persist_run(run_id: str, graph_name: str, status: str, input_data: dict, output_data: dict = None):
    conn = get_sqlite_connection()
    cursor = conn.cursor()
    now = datetime.now(timezone.utc).isoformat()
    cursor.execute(
        """INSERT INTO agent_runs (run_id, graph_name, status, input_data, output_data, started_at)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (run_id, graph_name, status, json.dumps(input_data), json.dumps(output_data or {}), now),
    )
    conn.commit()
    conn.close()


def _update_run_status(run_id: str, status: str, output_data: dict = None, error: str = None):
    conn = get_sqlite_connection()
    cursor = conn.cursor()
    now = datetime.now(timezone.utc).isoformat()
    completed_ts = now if status in ("completed", "error", "rejected") else None
    cursor.execute(
        """UPDATE agent_runs SET status = ?, output_data = ?, error_message = ?, completed_at = ?
           WHERE run_id = ?""",
        (status, json.dumps(output_data or {}), error, completed_ts, run_id),
    )
    conn.commit()
    conn.close()


def start_run(graph_name: str, initial_state: dict) -> dict:
    """Start a new agent run and return the run ID and initial state."""
    if graph_name not in GRAPH_REGISTRY:
        return {"error": f"Unknown graph: {graph_name}"}

    run_id = str(uuid.uuid4())
    checkpointer = _get_checkpointer()
    graph = get_graph(graph_name, checkpointer)
    needs_approval = graph_name in APPROVAL_GRAPHS
    thread_config = {"configurable": {"thread_id": run_id}}

    _persist_run(run_id, graph_name, "running", initial_state)

    try:
        result = graph.invoke(initial_state, config=thread_config)
        has_approval_content = result.get("draft_body") or result.get("cover_letter")
        if needs_approval and has_approval_content and not result.get("approved"):
            status = "awaiting_approval"
        else:
            status = "completed"

        _active_runs[run_id] = {
            "graph": graph,
            "graph_name": graph_name,
            "checkpointer": checkpointer,
            "config": thread_config,
            "state": result,
            "status": status,
        }

        _update_run_status(run_id, status, output_data=result)
    except Exception as e:
        _update_run_status(run_id, "error", error=str(e))
        return {"error": str(e)}

    state = _active_runs[run_id]["state"]
    return {
        "run_id": run_id,
        "status": _active_runs[run_id]["status"],
        "state": state,
        "approval_needed": needs_approval,
    }


def approve_run(run_id: str, approved: bool = True, updates: dict = None) -> dict:
    """Approve or reject a paused agent run."""
    run = _active_runs.get(run_id)
    if not run:
        return {"error": f"Run {run_id} not found or no longer resumable (server may have restarted)"}

    new_status = "approved" if approved else "rejected"
    run["status"] = new_status
    _update_run_status(run_id, new_status, output_data=run.get("state"))

    if approved:
        state_update = {"approved": True, **(updates or {})}
        try:
            run["graph"].update_state(run["config"], state_update)
            result = run["graph"].invoke(None, config=run["config"])
            run["state"] = result
            run["status"] = "completed"
            _update_run_status(run_id, "completed", output_data=result)
        except Exception as e:
            run["status"] = "error"
            run["error"] = str(e)
            _update_run_status(run_id, "error", error=str(e))
            return {"error": str(e)}

    return {
        "run_id": run_id,
        "status": run["status"],
        "state": run["state"],
    }


def get_run_status(run_id: str) -> dict:
    """Get the status of a run."""
    run = _active_runs.get(run_id)
    if run:
        return {
            "run_id": run_id,
            "status": run["status"],
            "graph_name": run["graph_name"],
            "state": run["state"],
            "error": run.get("error"),
        }

    try:
        conn = get_sqlite_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM agent_runs WHERE run_id = ?", (run_id,))
        row = cursor.fetchone()
        if not row:
            conn.close()
            return {"error": "Run not found"}

        row = dict(row)
        result = {
            "run_id": row["run_id"],
            "status": row["status"],
            "graph_name": row["graph_name"],
            "state": json.loads(row.get("output_data", "{}")),
            "input_data": json.loads(row.get("input_data", "{}")),
            "error": row.get("error_message"),
            "started_at": row.get("started_at"),
            "completed_at": row.get("completed_at"),
        }
        conn.close()
        return result
    except Exception as e:
        return {"error": f"Database error: {e}"}


def list_runs() -> list[dict]:
    """List all runs (persisted + active)."""
    try:
        conn = get_sqlite_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT run_id, graph_name, status, started_at, completed_at, error_message FROM agent_runs ORDER BY started_at DESC"
        )
        rows = cursor.fetchall()
        result = [dict(r) for r in rows]

        for r in result:
            rid = r["run_id"]
            if rid in _active_runs:
                r["active"] = True
                r["status"] = _active_runs[rid]["status"]

        conn.close()
        return result
    except Exception as e:
        import logging
        logging.getLogger("agents.runner").error(f"list_runs failed: {e}")
        return []


# ============================================================
# API-friendly wrappers
# ============================================================
def run_job_discovery(companies: list[str], platforms: list[str] = None, user_id: int = 0) -> dict:
    """Run the job discovery graph."""
    initial_state = {
        "user_id": user_id,
        "companies": companies,
        "current_index": 0,
        "platforms": platforms,
        "jobs_found": [],
        "errors": [],
        "completed": False,
    }
    return start_run("job_discovery", initial_state)


def run_cold_email(
    name: str,
    company: str,
    domain: str,
    title: str = None,
    custom_message: str = None,
    user_id: int = 0,
    contact_email: str = None,
) -> dict:
    """Run the cold email graph (pauses for approval before sending)."""
    initial_state = {
        "user_id": user_id,
        "contact_name": name,
        "contact_email": contact_email or "",
        "company": company,
        "domain": domain,
        "title": title,
        "custom_message": custom_message,
        "email_found": bool(contact_email),
        "already_emailed": False,
        "draft_subject": "",
        "draft_body": "",
        "approved": False,
        "sent": False,
        "error": None,
    }
    return start_run("cold_email", initial_state)


def run_auto_apply(min_fit_score: float = 0.7, user_id: int = 0) -> dict:
    """Run the auto-apply graph (pauses for approval before submitting)."""
    initial_state = {
        "user_id": user_id,
        "job_urls": [],
        "current_index": 0,
        "current_job_index": 0,
        "min_fit_score": min_fit_score,
        "high_fit_jobs": [],
        "cover_letter": "",
        "approved": False,
        "results": [],
        "errors": [],
        "completed": False,
    }
    return start_run("auto_apply", initial_state)


def run_follow_up(days_threshold: int = 7, user_id: int = 0) -> dict:
    """Run the follow-up graph."""
    initial_state = {
        "user_id": user_id,
        "days_threshold": days_threshold,
        "stale_applications": [],
        "current_index": 0,
        "draft_subject": "",
        "draft_body": "",
        "approved": False,
        "sent_results": [],
        "completed": False,
    }
    return start_run("follow_up", initial_state)


if __name__ == "__main__":
    # Quick test
    print("Available graphs:")
    for name in GRAPH_REGISTRY:
        print(f"  - {name}")
