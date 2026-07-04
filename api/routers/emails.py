"""
api/routers/emails.py
----------------------
Email draft, send, and history endpoints.
"""

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlite3 import Connection
from api.dependencies import get_db, verify_auth
from api.schemas.emails import (
    EmailDraftRequest,
    EmailDraftResponse,
    EmailSendRequest,
    EmailSendResponse,
    EmailHistoryItem,
    EmailHistoryResponse,
)
from email_drafter import draft_cold_email
from email_sender import send_email

router = APIRouter(prefix="/emails", tags=["emails"])


@router.post("/draft", response_model=EmailDraftResponse)
def draft_email(request: Request, req: EmailDraftRequest, _auth=Depends(verify_auth)):
    user_id = request.state.user["id"]
    body = draft_cold_email(req.name, req.company, req.title, req.custom_message, user_id)
    subject = f"Regarding opportunities at {req.company}"
    return EmailDraftResponse(subject=subject, body=body)


@router.post("/send", response_model=EmailSendResponse)
def send_email_endpoint(req: EmailSendRequest, db: Connection = Depends(get_db), _auth=Depends(verify_auth)):
    cursor = db.cursor()
    cursor.execute("SELECT email FROM contacts WHERE id = ?", (req.contact_id,))
    contact = cursor.fetchone()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    sent = send_email(contact["email"], req.subject, req.body)
    if not sent:
        raise HTTPException(status_code=500, detail="Failed to send email")

    cursor.execute(
        "INSERT INTO emails_sent (contact_id, subject, body, status) VALUES (?, ?, ?, 'sent')",
        (req.contact_id, req.subject, req.body),
    )
    db.commit()
    email_id = cursor.lastrowid

    return EmailSendResponse(success=True, email_id=email_id, message="Email sent")


@router.get("/history", response_model=EmailHistoryResponse)
def email_history(
    status: str = None,
    limit: int = 20,
    offset: int = 0,
    db: Connection = Depends(get_db),
    _auth=Depends(verify_auth),
):
    cursor = db.cursor()
    query = """
        SELECT es.id, c.name as contact_name, c.email as contact_email,
               c.company, es.subject, es.body, es.status, es.sent_at, es.follow_up_count
        FROM emails_sent es
        JOIN contacts c ON es.contact_id = c.id
    """
    params = []
    conditions = []
    if status:
        conditions.append("es.status = ?")
        params.append(status)
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY es.sent_at DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    cursor.execute(query, params)
    rows = cursor.fetchall()
    emails = [dict(r) for r in rows]

    count_query = "SELECT COUNT(*) FROM emails_sent es"
    if conditions:
        count_query += " WHERE " + " AND ".join(conditions)
    cursor.execute(count_query, params[:-2])
    total = cursor.fetchone()[0]

    return EmailHistoryResponse(emails=emails, total=total)
