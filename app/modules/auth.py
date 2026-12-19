# app/modules/auth/router.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app import models
from app.database import get_db
from app.core import security

router = APIRouter()

# Pydantic models for incoming data validation
class UserCreate(BaseModel):
    enrollment_number: str
    email: str
    password: str
    full_name: str
    role: str = "student"

class UserLogin(BaseModel):
    enrollment_number: str
    password: str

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
        role=user.role
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {"status": "success", "message": f"User {new_user.full_name} created successfully"}

@router.post("/login")
def login(user: UserLogin, db: Session = Depends(get_db)):
    # Find user
    db_user = db.query(models.User).filter(models.User.enrollment_number == user.enrollment_number).first()
    
    # Verify user exists and password is correct
    if not db_user or not security.verify_password(user.password, db_user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Generate JWT containing their ID and Role
    access_token = security.create_access_token(
        data={"sub": db_user.enrollment_number, "role": db_user.role}
    )
    
    return {"access_token": access_token, "token_type": "bearer"}