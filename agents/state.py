"""
agents/state.py
---------------
TypedDict state definitions for each agent graph.
"""

from typing import Annotated, Optional, TypedDict
from typing_extensions import NotRequired
import operator


class JobDiscoveryState(TypedDict):
    user_id: NotRequired[int]
    companies: list[str]
    current_index: int
    platforms: Optional[list[str]]
    jobs_found: list[dict]
    errors: list[str]
    completed: bool


class ColdEmailState(TypedDict):
    user_id: NotRequired[int]
    contact_name: str
    contact_email: str
    company: str
    domain: str
    title: Optional[str]
    custom_message: Optional[str]
    email_found: bool
    email_verified: NotRequired[bool]
    already_emailed: bool
    draft_subject: str
    draft_body: str
    approved: bool
    sent: bool
    error: Optional[str]


class AutoApplyState(TypedDict):
    user_id: NotRequired[int]
    job_urls: list[str]
    current_index: int
    current_job_index: int
    min_fit_score: float
    high_fit_jobs: list[dict]
    cover_letter: str
    approved: bool
    results: list[dict]
    errors: list[str]
    completed: bool


class FollowUpState(TypedDict):
    user_id: NotRequired[int]
    days_threshold: int
    stale_applications: list[dict]
    current_index: int
    draft_subject: str
    draft_body: str
    approved: bool
    sent_results: list[dict]
    completed: bool
