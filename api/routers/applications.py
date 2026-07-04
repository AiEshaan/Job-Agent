"""
api/routers/applications.py
----------------------------
Job application endpoints.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlite3 import Connection
from api.dependencies import get_db, verify_auth
from api.schemas.applications import (
    ApplicationResponse,
    ApplicationList,
    ApplicationUpdate,
    CreateApplicationRequest,
    ApplyRequest,
    ApplyResponse,
)
from auto_applier import apply_to_jobs_sync, record_application_in_db
from job_scraper import get_high_fit_jobs

router = APIRouter(prefix="/applications", tags=["applications"])


@router.get("", response_model=ApplicationList)
def list_applications(
    status: str = None,
    db: Connection = Depends(get_db),
    _auth=Depends(verify_auth),
):
    cursor = db.cursor()
    query = """
        SELECT a.id, a.job_id, j.title as job_title, j.company,
               a.status, a.applied_at, a.ats_score, a.notes
        FROM applications a
        JOIN jobs j ON a.job_id = j.id
    """
    params = []
    if status:
        query += " WHERE a.status = ?"
        params.append(status)
    query += " ORDER BY a.applied_at DESC"

    cursor.execute(query, params)
    rows = cursor.fetchall()
    applications = [dict(r) for r in rows]
    return ApplicationList(applications=applications, total=len(applications))


@router.post("", response_model=ApplicationResponse)
def create_application(req: CreateApplicationRequest, db: Connection = Depends(get_db), _auth=Depends(verify_auth)):
    cursor = db.cursor()
    cursor.execute("SELECT id FROM jobs WHERE id = ?", (req.job_id,))
    if not cursor.fetchone():
        raise HTTPException(status_code=404, detail="Job not found")
    cursor.execute("SELECT id FROM applications WHERE job_id = ?", (req.job_id,))
    if cursor.fetchone():
        raise HTTPException(status_code=409, detail="Application already exists for this job")
    cursor.execute("INSERT INTO applications (job_id, status) VALUES (?, 'pending')", (req.job_id,))
    db.commit()
    app_id = cursor.lastrowid
    cursor.execute("""
        SELECT a.id, a.job_id, j.title as job_title, j.company,
               a.status, a.applied_at, a.ats_score, a.notes
        FROM applications a
        JOIN jobs j ON a.job_id = j.id
        WHERE a.id = ?
    """, (app_id,))
    return dict(cursor.fetchone())


@router.post("/apply", response_model=ApplyResponse)
def apply_to_job(req: ApplyRequest, _auth=Depends(verify_auth)):
    results = apply_to_jobs_sync([req.job_url], headless=req.headless)
    result = results[0] if results else {"success": False, "message": "No result"}

    if result.get("success") and result.get("application_id"):
        return ApplyResponse(
            success=True,
            message=result["message"],
            application_id=result["application_id"],
        )
    return ApplyResponse(success=False, message=result.get("message", "Application failed"))


@router.post("/apply-high-fit")
def apply_to_high_fit_jobs(min_fit: float = 0.7, headless: bool = True, _auth=Depends(verify_auth)):
    high_fit_jobs = get_high_fit_jobs(min_fit)
    if not high_fit_jobs:
        return {"message": f"No jobs with fit score >= {min_fit}", "applied": 0}

    job_urls = [job["url"] for job in high_fit_jobs]
    results = apply_to_jobs_sync(job_urls, headless=headless)

    applied = 0
    for i, result in enumerate(results):
        if result.get("success"):
            record_application_in_db(high_fit_jobs[i]["id"], "submitted")
            applied += 1

    return {"message": f"Applied to {applied}/{len(results)} jobs", "applied": applied}


@router.put("/{app_id}", response_model=ApplicationResponse)
def update_application(app_id: int, updates: ApplicationUpdate, db: Connection = Depends(get_db), _auth=Depends(verify_auth)):
    cursor = db.cursor()
    cursor.execute("SELECT id FROM applications WHERE id = ?", (app_id,))
    if not cursor.fetchone():
        raise HTTPException(status_code=404, detail="Application not found")

    update_data = updates.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")

    set_clause = ", ".join(f"{k} = ?" for k in update_data)
    values = list(update_data.values())
    values.append(app_id)
    cursor.execute(f"UPDATE applications SET {set_clause} WHERE id = ?", values)
    db.commit()

    cursor.execute("""
        SELECT a.id, a.job_id, j.title as job_title, j.company,
               a.status, a.applied_at, a.ats_score, a.notes
        FROM applications a
        JOIN jobs j ON a.job_id = j.id
        WHERE a.id = ?
    """, (app_id,))
    return dict(cursor.fetchone())


@router.get("/{app_id}", response_model=ApplicationResponse)
def get_application(app_id: int, db: Connection = Depends(get_db), _auth=Depends(verify_auth)):
    cursor = db.cursor()
    cursor.execute("""
        SELECT a.id, a.job_id, j.title as job_title, j.company,
               a.status, a.applied_at, a.ats_score, a.notes
        FROM applications a
        JOIN jobs j ON a.job_id = j.id
        WHERE a.id = ?
    """, (app_id,))
    row = cursor.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Application not found")
    return dict(row)
