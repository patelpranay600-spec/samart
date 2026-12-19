# app/models.py
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime, Float
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    enrollment_number = Column(String, unique=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    full_name = Column(String)
    role = Column(String) # "student", "professor", "admin"
    department = Column(String)
    academic_year = Column(Integer, nullable=True)
    section = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)

    # Relationships (Links to other tables)
    sessions_taught = relationship("ClassSession", back_populates="professor")
    attendance_records = relationship("Attendance", back_populates="student")

class Subject(Base):
    __tablename__ = "subjects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True) # e.g., "Basic Electrical Engineering"
    code = Column(String, unique=True, index=True) # e.g., "BEE-101"
    department = Column(String)

    sessions = relationship("ClassSession", back_populates="subject")

class ClassSession(Base):
    __tablename__ = "class_sessions"

    id = Column(Integer, primary_key=True, index=True)
    subject_id = Column(Integer, ForeignKey("subjects.id"))
    professor_id = Column(Integer, ForeignKey("users.id"))
    date = Column(DateTime, default=datetime.utcnow)
    room_number = Column(String)
    
    # Geofencing coordinates for the anti-proxy system
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True) # True while the professor's QR code is rolling

    subject = relationship("Subject", back_populates="sessions")
    professor = relationship("User", back_populates="sessions_taught")
    attendances = relationship("Attendance", back_populates="session")

class Attendance(Base):
    __tablename__ = "attendance_records"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("users.id"))
    session_id = Column(Integer, ForeignKey("class_sessions.id"))
    timestamp = Column(DateTime, default=datetime.utcnow)
    status = Column(String, default="Present") # Can be "Present", "Absent", or "Proxy-Flagged"

    student = relationship("User", back_populates="attendance_records")
    session = relationship("ClassSession", back_populates="attendances")

# ==========================================
# CANTEEN / MESS MODULE MODELS
# ==========================================

class MenuItem(Base):
    __tablename__ = "menu_items"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    price = Column(Float)
    category = Column(String)
    is_veg = Column(Boolean, default=True)
    image_url = Column(String, default="https://via.placeholder.com/150")

class CanteenOrder(Base):
    __tablename__ = "canteen_orders"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, index=True)
    total_amount = Column(Float)
    payment_method = Column(String, default="UPI")
    status = Column(String, default="Sent to Kitchen")
    timestamp = Column(DateTime, default=datetime.utcnow)