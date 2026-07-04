from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class JobResponse(BaseModel):
    id: int
    title: str
    company: str
    url: str
    location: Optional[str] = None
    source: Optional[str] = None
    fit_score: float
    found_at: Optional[str] = None


class JobList(BaseModel):
    jobs: list[JobResponse]
    total: int


class ScrapeRequest(BaseModel):
    companies: list[str]
    platforms: Optional[list[str]] = None
