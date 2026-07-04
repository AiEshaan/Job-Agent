from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class ApplicationResponse(BaseModel):
    id: int
    job_id: int
    job_title: Optional[str] = None
    company: Optional[str] = None
    status: str
    applied_at: Optional[str] = None
    ats_score: Optional[float] = None
    notes: Optional[str] = None


class ApplicationList(BaseModel):
    applications: list[ApplicationResponse]
    total: int


class ApplicationUpdate(BaseModel):
    status: Optional[str] = None
    notes: Optional[str] = None
    ats_score: Optional[float] = None


class CreateApplicationRequest(BaseModel):
    job_id: int


class ApplyRequest(BaseModel):
    job_url: str
    headless: bool = True


class ApplyResponse(BaseModel):
    success: bool
    message: str
    application_id: Optional[int] = None


class StatsResponse(BaseModel):
    total_contacts: int
    total_emails_sent: int
    total_jobs_found: int
    total_applications: int
    recent_activity: list[dict]
