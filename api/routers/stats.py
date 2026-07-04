"""
api/routers/stats.py
---------------------
Dashboard statistics endpoint.
"""

from fastapi import APIRouter, Depends
from sqlite3 import Connection
from api.dependencies import get_db, verify_auth
from api.schemas.applications import StatsResponse

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("/dashboard", response_model=StatsResponse)
def dashboard_stats(db: Connection = Depends(get_db), _auth=Depends(verify_auth)):
    cursor = db.cursor()

    cursor.execute("SELECT COUNT(*) FROM contacts")
    total_contacts = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM emails_sent")
    total_emails_sent = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM jobs")
    total_jobs_found = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM applications")
    total_applications = cursor.fetchone()[0]

    cursor.execute("""
        SELECT 'Email' as type, c.name, c.company, es.sent_at as date
        FROM emails_sent es
        JOIN contacts c ON es.contact_id = c.id
        UNION ALL
        SELECT 'Application' as type, j.title, j.company, a.applied_at as date
        FROM applications a
        JOIN jobs j ON a.job_id = j.id
        ORDER BY date DESC
        LIMIT 10
    """)
    recent = [{"type": r[0], "title": r[1], "company": r[2], "date": r[3]} for r in cursor.fetchall()]

    return StatsResponse(
        total_contacts=total_contacts,
        total_emails_sent=total_emails_sent,
        total_jobs_found=total_jobs_found,
        total_applications=total_applications,
        recent_activity=recent,
    )
