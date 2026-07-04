from pydantic import BaseModel
from typing import Optional


class ContactBase(BaseModel):
    name: str
    email: str
    company: Optional[str] = None
    title: Optional[str] = None


class ContactCreate(ContactBase):
    source: str = "manual"


class ContactResponse(ContactBase):
    id: int
    source: str
    created_at: Optional[str] = None


class ContactUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    company: Optional[str] = None
    title: Optional[str] = None


class ContactList(BaseModel):
    contacts: list[ContactResponse]
    total: int
