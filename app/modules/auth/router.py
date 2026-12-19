# app/modules/auth/router.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app import models
from app.database import get_db
from app.core import security
from typing import Optional
from sqlalchemy.exc import IntegrityError

router = APIRouter()

# --- Pydantic Schemas ---
class UserCreate(BaseModel):
    enrollment_number: str
    email: str
    password: str
    full_name: str
    role: str = "student"
    department: Optional[str] = None
    academic_year: Optional[int] = None
    section: Optional[str] = None

class UserLogin(BaseModel):
    enrollment_number: str
    password: str

# --- API Endpoints ---
@router.post("/register")
def register_user(user: UserCreate, db: Session = Depends(get_db)):
    # Check if user already exists
    db_user = db.query(models.User).filter(models.User.enrollment_number == user.enrollment_number).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Enrollment number already registered")
    
# Hash password and save user
    hashed_password = security.get_password_hash(user.password)
    new_user = models.User(
        enrollment_number=user.enrollment_number,
        email=user.email,
        hashed_password=hashed_password,
        full_name=user.full_name,
        role=user.role,
        # YOU NEED TO ADD THESE THREE LINES:
        department=user.department,
        academic_year=user.academic_year,
        section=user.section
    )
    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)  # keep whatever variable name your code uses
    except IntegrityError as e:
        db.rollback()
        err_msg = str(e.orig)
        if "users.email" in err_msg:
            detail = "This email is already registered."
        elif "users.enrollment_number" in err_msg:
            detail = "This enrollment number is already registered."
        else:
            detail = f"Database constraint error: {err_msg}"
        raise HTTPException(status_code=400, detail=detail)
        
    return {
        "status": "success", 
        "message": f"User {new_user.full_name} created successfully",
        "user_id": new_user.id  # <-- This will tell you exactly what ID to use for the session!
    }

@router.post("/login")
def login(user: UserLogin, db: Session = Depends(get_db)):
    # Find user
    db_user = db.query(models.User).filter(models.User.enrollment_number == user.enrollment_number).first()
    
    # Verify user exists and password is correct
    if not db_user or not security.verify_password(user.password, db_user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Generate JWT
    access_token = security.create_access_token(
        data={"sub": db_user.enrollment_number, "role": db_user.role}
    )
    
    # UPGRADE: Return the specific User ID and details back to the frontend
    return {
        "access_token": access_token, 
        "token_type": "bearer",
        "user_id": db_user.id,
        "role": db_user.role,
        "full_name": db_user.full_name
    }

@router.get("/users")
def get_users(
    role: Optional[str] = "student",
    department: Optional[str] = None,
    year: Optional[int] = None,
    section: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Fetches a filtered list of users (defaults to students)."""
    
    # Start the query, filtering by role
    query = db.query(models.User).filter(models.User.role == role)
    
    # Apply dynamic filters
    if department:
        query = query.filter(models.User.department == department)
    if year:
        query = query.filter(models.User.academic_year == year)
    if section:
        query = query.filter(models.User.section == section)
        
    users = query.all()
    
    # Format the data
    formatted_users = []
    for user in users:
        formatted_users.append({
            "id": user.id,
            "enrollment_number": user.enrollment_number,
            "full_name": user.full_name,
            "email": user.email,
            "department": user.department,
            "academic_year": user.academic_year,
            "section": user.section
        })
        
    return {
        "status": "success",
        "total_count": len(formatted_users),
        "data": formatted_users
    }