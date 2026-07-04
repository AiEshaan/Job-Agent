"""
api/routers/contacts.py
------------------------
Contacts CRUD endpoints.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlite3 import Connection
from api.dependencies import get_db, verify_auth
from api.schemas.contacts import ContactCreate, ContactUpdate, ContactResponse, ContactList

router = APIRouter(prefix="/contacts", tags=["contacts"])


@router.get("", response_model=ContactList)
def list_contacts(db: Connection = Depends(get_db), _auth=Depends(verify_auth)):
    cursor = db.cursor()
    cursor.execute("SELECT id, name, email, company, title, source, created_at FROM contacts ORDER BY created_at DESC")
    rows = cursor.fetchall()
    contacts = [dict(r) for r in rows]
    return ContactList(contacts=contacts, total=len(contacts))


@router.post("", response_model=ContactResponse)
def create_contact(contact: ContactCreate, db: Connection = Depends(get_db), _auth=Depends(verify_auth)):
    cursor = db.cursor()
    try:
        cursor.execute(
            "INSERT INTO contacts (name, email, company, title, source) VALUES (?, ?, ?, ?, ?)",
            (contact.name, contact.email, contact.company, contact.title, contact.source),
        )
        db.commit()
        contact_id = cursor.lastrowid
        cursor.execute("SELECT id, name, email, company, title, source, created_at FROM contacts WHERE id = ?", (contact_id,))
        return dict(cursor.fetchone())
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{contact_id}", response_model=ContactResponse)
def get_contact(contact_id: int, db: Connection = Depends(get_db), _auth=Depends(verify_auth)):
    cursor = db.cursor()
    cursor.execute("SELECT id, name, email, company, title, source, created_at FROM contacts WHERE id = ?", (contact_id,))
    row = cursor.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Contact not found")
    return dict(row)


@router.put("/{contact_id}", response_model=ContactResponse)
def update_contact(contact_id: int, contact: ContactUpdate, db: Connection = Depends(get_db), _auth=Depends(verify_auth)):
    cursor = db.cursor()
    cursor.execute("SELECT id FROM contacts WHERE id = ?", (contact_id,))
    if not cursor.fetchone():
        raise HTTPException(status_code=404, detail="Contact not found")

    updates = contact.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    set_clause = ", ".join(f"{k} = ?" for k in updates)
    values = list(updates.values())
    values.append(contact_id)
    cursor.execute(f"UPDATE contacts SET {set_clause} WHERE id = ?", values)
    db.commit()

    cursor.execute("SELECT id, name, email, company, title, source, created_at FROM contacts WHERE id = ?", (contact_id,))
    return dict(cursor.fetchone())


@router.delete("/{contact_id}")
def delete_contact(contact_id: int, db: Connection = Depends(get_db), _auth=Depends(verify_auth)):
    cursor = db.cursor()
    cursor.execute("DELETE FROM contacts WHERE id = ?", (contact_id,))
    db.commit()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Contact not found")
    return {"message": "Contact deleted"}
