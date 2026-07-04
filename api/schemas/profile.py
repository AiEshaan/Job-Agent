from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime


class ProfileBase(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    linkedin: Optional[str] = None
    github: Optional[str] = None
    target_roles: list[str] = []
    target_locations: list[str] = []
    summary: Optional[str] = None
    skills: list[str] = []
    experience: list[dict] = []
    education: list[dict] = []
    projects: list[dict] = []
    resume_text: Optional[str] = None


class ProfileResponse(ProfileBase):
    resume_text: Optional[str] = None
    has_resume_file: bool = False


class ProfileUpdate(ProfileBase):
    pass