# app/modules/academic/router.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from app import models
from app.database import get_db

router = APIRouter()

# --- Pydantic Schemas ---
class SubjectCreate(BaseModel):
    name: str
    code: str
    department: str

class SessionCreate(BaseModel):
    subject_id: int
    professor_id: int
    room_number: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None

# --- Subject Endpoints ---
@router.post("/subjects")
def create_subject(subject: SubjectCreate, db: Session = Depends(get_db)):
    db_subject = db.query(models.Subject).filter(models.Subject.code == subject.code).first()
    if db_subject:
        raise HTTPException(status_code=400, detail="Subject code already exists")
    
    new_subject = models.Subject(**subject.dict())
    db.add(new_subject)
    db.commit()
    db.refresh(new_subject)
    return {"status": "success", "message": f"Subject {new_subject.code} created", "subject_id": new_subject.id}

@router.get("/subjects")
def get_all_subjects(db: Session = Depends(get_db)):
    subjects = db.query(models.Subject).all()
    return {
        "status": "success",
        "data": [{"id": s.id, "name": s.name, "code": s.code, "department": s.department} for s in subjects]
    }

# --- Class Session Endpoints ---
@router.post("/sessions")
def create_session(session: SessionCreate, db: Session = Depends(get_db)):
    # Verify professor exists
    prof = db.query(models.User).filter(models.User.id == session.professor_id, models.User.role == "professor").first()
    if not prof:
        raise HTTPException(status_code=400, detail="Invalid professor ID")
        
    # Verify subject exists
    subj = db.query(models.Subject).filter(models.Subject.id == session.subject_id).first()
    if not subj:
        raise HTTPException(status_code=400, detail="Invalid subject ID")

    new_session = models.ClassSession(
        subject_id=session.subject_id,
        professor_id=session.professor_id,
        room_number=session.room_number,
        latitude=session.latitude,
        longitude=session.longitude
    )
    db.add(new_session)
    db.commit()
    db.refresh(new_session)
    
    return {"status": "success", "session_id": new_session.id}