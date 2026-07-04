from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class EmailDraftRequest(BaseModel):
    name: str
    company: str
    title: Optional[str] = None
    custom_message: Optional[str] = None


class EmailDraftResponse(BaseModel):
    subject: str
    body: str
    contact_id: Optional[int] = None


class EmailSendRequest(BaseModel):
    contact_id: int
    subject: str
    body: str


class EmailSendResponse(BaseModel):
    success: bool
    email_id: Optional[int] = None
    message: str


class EmailHistoryItem(BaseModel):
    id: int
    contact_name: str
    contact_email: str
    company: Optional[str]
    subject: str
    body: Optional[str] = None
    status: str
    sent_at: Optional[str]
    follow_up_count: int


class EmailHistoryResponse(BaseModel):
    emails: list[EmailHistoryItem]
    total: int
