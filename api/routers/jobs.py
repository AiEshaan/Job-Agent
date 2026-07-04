"""
api/routers/jobs.py
--------------------
Job scraping and query endpoints.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlite3 import Connection
from typing import Optional
from api.dependencies import get_db, verify_auth
from api.schemas.jobs import JobResponse, JobList, ScrapeRequest
from job_scraper import scrape_company

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("", response_model=JobList)
def list_jobs(
    min_fit: Optional[float] = Query(None, ge=0, le=1),
    company: Optional[str] = None,
    limit: int = Query(20, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Connection = Depends(get_db),
    _auth=Depends(verify_auth),
):
    cursor = db.cursor()
    query = "SELECT id, title, company, url, source, fit_score, found_at FROM jobs"
    params = []
    conditions = []

    if min_fit is not None:
        conditions.append("fit_score >= ?")
        params.append(min_fit)
    if company:
        conditions.append("company LIKE ?")
        params.append(f"%{company}%")

    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY fit_score DESC, found_at DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    cursor.execute(query, params)
    rows = cursor.fetchall()
    jobs = [dict(r) for r in rows]

    count_query = "SELECT COUNT(*) FROM jobs"
    if conditions:
        count_query += " WHERE " + " AND ".join(conditions)
    cursor.execute(count_query, params[:-2])
    total = cursor.fetchone()[0]

    return JobList(jobs=jobs, total=total)


@router.post("/scrape")
def scrape_jobs(req: ScrapeRequest, _auth=Depends(verify_auth)):
    results = {}
    for company in req.companies:
        jobs = scrape_company(company, req.platforms)
        results[company] = {
            "jobs_found": len(jobs),
            "jobs": [{"title": j["title"], "fit_score": j.get("fit_score", 0)} for j in jobs],
        }
    return {"results": results}


@router.delete("/{job_id}")
def delete_job(job_id: int, db: Connection = Depends(get_db), _auth=Depends(verify_auth)):
    cursor = db.cursor()
    cursor.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
    db.commit()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"message": "Job deleted"}


@router.get("/{job_id}", response_model=JobResponse)
def get_job(job_id: int, db: Connection = Depends(get_db), _auth=Depends(verify_auth)):
    cursor = db.cursor()
    cursor.execute(
        "SELECT id, title, company, url, source, fit_score, found_at FROM jobs WHERE id = ?",
        (job_id,),
    )
    row = cursor.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Job not found")
    return dict(row)
