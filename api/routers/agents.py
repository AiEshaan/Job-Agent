"""
api/routers/agents.py
---------------------
API endpoints for specialized AI agents:
- ATS Scorer
- Cover Letter Generator
- Recruiter Finder
- Follow-up Agent
"""

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from typing import Optional

from agents.ats_scorer import score_resume
from agents.cover_letter import generate_cover_letter, generate_cold_email
from agents.recruiter_finder import find_recruiters
from agents.runner import (
    run_follow_up, run_cold_email, run_auto_apply, run_job_discovery,
    approve_run, get_run_status, list_runs,
)
from api.dependencies import verify_auth
from api.routers.profile import load_profile

router = APIRouter(prefix="/agents", tags=["agents"])


# ============================================================
# ATS Scorer
# ============================================================
class ATSScoreRequest(BaseModel):
    job_description: str
    resume_text: Optional[str] = None
    job_id: Optional[int] = None


class ATSScoreResponse(BaseModel):
    score: Optional[int] = None
    missing_keywords: list[str]
    keyword_match_details: dict
    suggestions: list[str]


@router.post("/ats-score", response_model=ATSScoreResponse)

def ats_score(request: Request, req: ATSScoreRequest, _auth=Depends(verify_auth)):
    """Score a resume against a job description for ATS compatibility.
    If resume_text is not provided, uses the stored resume from the user profile."""
    user_id = request.state.user["id"]
    resume_text = req.resume_text
    if not resume_text:
        profile = load_profile(user_id)
        resume_text = profile.get("resume_text", "")
    if not resume_text:
        raise HTTPException(status_code=400, detail="No resume text provided and no resume uploaded in profile")
    try:
        result = score_resume(req.job_description, resume_text, req.job_id)
        return ATSScoreResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================
# Cover Letter Generator
# ============================================================
class CoverLetterRequest(BaseModel):
    job_title: str
    company: str
    job_description: str
    company_research: str = ""
    tone: str = "professional"


class CoverLetterResponse(BaseModel):
    cover_letter: str


@router.post("/cover-letter", response_model=CoverLetterResponse)

def cover_letter(request: Request, req: CoverLetterRequest, _auth=Depends(verify_auth)):
    """Generate a personalized cover letter."""
    user_id = request.state.user["id"]
    try:
        letter = generate_cover_letter(
            req.job_title, req.company, req.job_description,
            req.company_research, req.tone, user_id,
        )
        return CoverLetterResponse(cover_letter=letter)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================
# Cold Email Generator
# ============================================================
class ColdEmailRequest(BaseModel):
    recruiter_name: str
    company: str
    job_title: str = ""
    custom_message: str = ""


class ColdEmailResponse(BaseModel):
    email_body: str


@router.post("/cold-email", response_model=ColdEmailResponse)

def cold_email(request: Request, req: ColdEmailRequest, _auth=Depends(verify_auth)):
    """Generate a cold email to a recruiter."""
    user_id = request.state.user["id"]
    try:
        email = generate_cold_email(
            req.recruiter_name, req.company,
            req.job_title, req.custom_message, user_id,
        )
        return ColdEmailResponse(email_body=email)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================
# Recruiter Finder
# ============================================================
class RecruiterFindRequest(BaseModel):
    company: str
    domain: str
    title_hints: Optional[list[str]] = None


@router.post("/find-recruiters")
def recruiter_find(req: RecruiterFindRequest, _auth=Depends(verify_auth)):
    """Find potential recruiters at a company."""
    try:
        recruiters = find_recruiters(req.company, req.domain, req.title_hints)
        return {"recruiters": recruiters, "total": len(recruiters)}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================
# Follow-up Agent
# ============================================================
class FollowUpStartRequest(BaseModel):
    days_threshold: int = 7


class FollowUpApproveRequest(BaseModel):
    run_id: str
    approved: bool = True


FOLLOW_UP_STATUS_MAP = {
    "awaiting_approval": "waiting",
    "approved": "approved",
    "rejected": "rejected",
    "completed": "completed",
    "running": "running",
    "error": "error",
}


def _transform_follow_up(result: dict) -> dict:
    """Transform backend follow-up response to match frontend FollowUpRun shape."""
    state = result.get("state", {})
    status = FOLLOW_UP_STATUS_MAP.get(result.get("status", ""), result.get("status", ""))

    drafts = []
    stale = state.get("stale_applications", [])
    current_index = state.get("current_index", 0)

    for i, app in enumerate(stale):
        is_current = (i == current_index and status == "waiting")
        is_sent = i < current_index
        is_pending = i > current_index

        if is_current and state.get("draft_subject") and state.get("draft_body"):
            drafts.append({
                "to": f"{app.get('company', '')} - {app.get('title', '')}",
                "subject": state["draft_subject"],
                "body": state["draft_body"],
                "approved": state.get("approved"),
            })
        elif is_sent:
            sent_result = next((r for r in state.get("sent_results", []) if r.get("app_id") == app.get("id")), None)
            drafts.append({
                "to": f"{app.get('company', '')} - {app.get('title', '')}",
                "subject": f"Follow-up on {app.get('title', '')} application at {app.get('company', '')}",
                "body": "(sent)" if sent_result and sent_result.get("sent") else "(failed)",
                "approved": True,
            })
        elif is_pending:
            drafts.append({
                "to": f"{app.get('company', '')} - {app.get('title', '')}",
                "subject": f"Follow-up on {app.get('title', '')} application at {app.get('company', '')}",
                "body": "(awaiting draft)",
                "approved": None,
            })

    message = None
    if status == "completed":
        sent = len(state.get("sent_results", []))
        total = len(stale)
        message = f"Follow-up run completed. {sent}/{total} email(s) sent."
    elif status == "waiting":
        remaining = len(stale) - current_index
        message = f"{remaining} draft(s) awaiting your approval."

    return {
        "run_id": result.get("run_id"),
        "status": status,
        "drafts": drafts,
        "message": message,
    }


@router.post("/follow-up/start")

def follow_up_start(request: Request, req: FollowUpStartRequest, _auth=Depends(verify_auth)):
    """Start a follow-up agent run for stale applications."""
    user_id = getattr(request.state, "user", {}).get("id", 0)
    result = run_follow_up(req.days_threshold, user_id=user_id)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return _transform_follow_up(result)


@router.post("/follow-up/approve")
def follow_up_approve(req: FollowUpApproveRequest, _auth=Depends(verify_auth)):
    """Approve or reject a follow-up draft."""
    result = approve_run(req.run_id, req.approved)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return _transform_follow_up(result)


class FollowUpApproveAllRequest(BaseModel):
    run_id: str
    approved: bool = True


@router.post("/follow-up/approve-all")
def follow_up_approve_all(req: FollowUpApproveAllRequest, _auth=Depends(verify_auth)):
    """Approve or reject all remaining follow-up drafts in a run."""
    result = approve_run(req.run_id, req.approved)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return _transform_follow_up(result)


@router.get("/follow-up/status/{run_id}")
def follow_up_status(run_id: str, _auth=Depends(verify_auth)):
    """Get the status of a follow-up run."""
    result = get_run_status(run_id)
    if result.get("error"):
        raise HTTPException(status_code=404, detail=result["error"])
    return _transform_follow_up(result)


# ============================================================
# Cold Email Graph (LangGraph HITL)
# ============================================================
class ColdEmailGraphStartRequest(BaseModel):
    name: str
    company: str
    domain: str
    title: str = ""
    custom_message: str = ""
    contact_email: str = ""


@router.post("/cold-email-graph")

def cold_email_graph_start(request: Request, req: ColdEmailGraphStartRequest, _auth=Depends(verify_auth)):
    """Start a cold email graph run (pauses for human approval before sending)."""
    user_id = getattr(request.state, "user", {}).get("id", 0)
    result = run_cold_email(
        req.name, req.company, req.domain,
        req.title or None, req.custom_message or None,
        user_id=user_id,
        contact_email=req.contact_email or None,
    )
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


class GraphApproveRequest(BaseModel):
    run_id: str
    approved: bool = True


@router.post("/cold-email-graph/approve")
def cold_email_graph_approve(req: GraphApproveRequest, _auth=Depends(verify_auth)):
    """Approve or reject a cold email draft."""
    result = approve_run(req.run_id, req.approved)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.get("/cold-email-graph/status/{run_id}")
def cold_email_graph_status(run_id: str, _auth=Depends(verify_auth)):
    """Get the status of a cold email run."""
    result = get_run_status(run_id)
    if result.get("error"):
        raise HTTPException(status_code=404, detail=result["error"])
    return result


# ============================================================
# Auto-Apply Graph (LangGraph HITL)
# ============================================================
class AutoApplyGraphStartRequest(BaseModel):
    min_fit_score: float = 0.7


@router.post("/auto-apply-graph")

def auto_apply_graph_start(request: Request, req: AutoApplyGraphStartRequest, _auth=Depends(verify_auth)):
    """Start an auto-apply graph run (pauses for human approval before submitting)."""
    user_id = getattr(request.state, "user", {}).get("id", 0)
    result = run_auto_apply(req.min_fit_score, user_id=user_id)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.post("/auto-apply-graph/approve")
def auto_apply_graph_approve(req: GraphApproveRequest, _auth=Depends(verify_auth)):
    """Approve or reject an auto-apply submission."""
    result = approve_run(req.run_id, req.approved)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.get("/auto-apply-graph/status/{run_id}")
def auto_apply_graph_status(run_id: str, _auth=Depends(verify_auth)):
    """Get the status of an auto-apply run."""
    result = get_run_status(run_id)
    if result.get("error"):
        raise HTTPException(status_code=404, detail=result["error"])
    return result


# ============================================================
# Job Discovery Agent
# ============================================================
class JobDiscoveryRequest(BaseModel):
    companies: list[str]
    platforms: list[str] = ["greenhouse", "lever"]


@router.post("/job-discovery")

def job_discovery(request: Request, req: JobDiscoveryRequest, _auth=Depends(verify_auth)):
    """Discover jobs from target companies across job boards."""
    user_id = request.state.user["id"]
    result = run_job_discovery(req.companies, req.platforms, user_id)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


# ============================================================
# List all runs
# ============================================================
@router.get("/runs")
def runs_list(_auth=Depends(verify_auth)):
    """List all agent runs (persisted + active)."""
    return {"runs": list_runs()}
