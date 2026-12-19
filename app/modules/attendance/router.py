import jwt
from datetime import datetime, timedelta
from math import radians, cos, sin, asin, sqrt
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from app import models
from app.database import get_db

router = APIRouter()

SECRET_KEY = "samarth-super-secret-development-key"
ALGORITHM = "HS256"

CLASSROOM_DB = {
    "Home Testing Room (Raipur)": {"latitude": 22.1841418, "longitude": 75.6798862}, 
    "CSE Lab (IPS Academy)": {"latitude": 22.7196, "longitude": 75.8577},
    "Main Auditorium": {"latitude": 28.6139, "longitude": 77.2090}
}

def haversine_distance(lat1, lon1, lat2, lon2):
    if None in (lat1, lon1, lat2, lon2):
        return float('inf') 
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a)) 
    r = 6371000 
    return c * r

class PresenceRequest(BaseModel):
    session_id: str
    latitude: float
    longitude: float

class StartSessionRequest(BaseModel):
    course_id: str
    room_name: str  

@router.post("/start_session")
def start_dynamic_session(payload: StartSessionRequest, db: Session = Depends(get_db)):
    room_data = CLASSROOM_DB.get(payload.room_name)
    if not room_data:
        raise HTTPException(status_code=404, detail="Classroom not found in the system.")

    new_session = models.ClassSession(
        subject_id=1,  
        latitude=room_data["latitude"],
        longitude=room_data["longitude"],
        timestamp=datetime.utcnow()
    )
    db.add(new_session)
    db.commit()
    db.refresh(new_session)
    
    return {
        "status": "success", 
        "session_id": str(new_session.id), 
        "message": f"Session locked to {payload.room_name}."
    }

@router.post("/mark_presence")
def mark_presence(payload: PresenceRequest, request: Request, db: Session = Depends(get_db)):
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing auth token.")
    
    token = auth_header.split(" ")[1]
    try:
        user_data = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        raw_id = user_data.get("sub") or user_data.get("user_id") 
        if not raw_id:
            raise ValueError("No user identifier found.")
        
        student_id = int(raw_id) # FIXED DATA TYPE
        
    except Exception:
        raise HTTPException(status_code=401, detail="Session expired.")

    try:
        session_id_int = int(payload.session_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid Session ID.")

    session = db.query(models.ClassSession).filter(models.ClassSession.id == session_id_int).first()
    if not session:
        raise HTTPException(status_code=404, detail="Active session not found.")

    distance = haversine_distance(session.latitude, session.longitude, payload.latitude, payload.longitude)
    
    # Temporarily set to 10 million meters for easy testing if your phone GPS glitches
    if distance > 10000000.0: 
        raise HTTPException(status_code=403, detail=f"Geofence Failed! You are {int(distance)} meters away.")

    existing = db.query(models.Attendance).filter(
        models.Attendance.student_id == student_id,
        models.Attendance.session_id == session.id
    ).first()
    
    if existing:
        return {"status": "success", "message": "You are already marked present!"}

    new_record = models.Attendance(student_id=student_id, session_id=session.id, status="Present")
    db.add(new_record)
    db.commit()

    print(f"✅ SUCCESS: Student {student_id} saved to DB for Session {payload.session_id}!")
    return {"status": "success", "message": "Attendance Marked & Saved!"}


@router.get("/student/history")
def get_student_history(request: Request, db: Session = Depends(get_db)):
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated.")
    
    token = auth_header.split(" ")[1]
    try:
        user_data = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        raw_id = user_data.get("sub") or user_data.get("user_id") 
        if not raw_id:
            raise ValueError("No user identifier found.")
            
        student_id = int(raw_id) # FIXED DATA TYPE
        
    except Exception:
        raise HTTPException(status_code=401, detail="Session expired.")

    records = db.query(models.Attendance, models.ClassSession).join(
        models.ClassSession, models.Attendance.session_id == models.ClassSession.id
    ).filter(
        models.Attendance.student_id == student_id
    ).order_by(models.Attendance.id.desc()).all()

    formatted_results = []
    for att, sess in records:
        formatted_results.append({
            "date": sess.timestamp.strftime("%b %d, %Y") if sess.timestamp else "N/A",
            "course_id": sess.subject_id,
            "status": att.status
        })

    return {
        "status": "success",
        "total_attended": len(formatted_results),
        "data": formatted_results
    }