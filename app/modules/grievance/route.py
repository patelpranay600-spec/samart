from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
import json
import sqlite3
from .database import get_grievance_db
from pydantic import BaseModel

# Change from Blueprint to APIRouter
grievance_router = APIRouter()

# --- PYDANTIC SCHEMAS ---
class GrievanceSubmission(BaseModel):
    grievance_id: str = Field(..., description="The student's ephemeral client public key")
    encrypted_message: str = Field(..., max_length=65535, description="RSA-OAEP Base64 ciphertext")

# --- ENDPOINTS ---

@grievance_router.get("/crypto/config")
def get_crypto_config():
    """Delivers the active institutional public key to the web portal client."""
    # Getting a direct connection object manually from our generator function
    db_gen = get_grievance_db()
    conn = next(db_gen)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT public_key_jwk FROM system_crypto_config WHERE status = 'active' LIMIT 1")
        row = cursor.fetchone()
        
        if not row:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
                detail="Cryptographic matrix configuration uninitialized."
            )
            
        return {
            "algorithm": "RSA-OAEP-256",
            "public_key": json.loads(row["public_key_jwk"])
        }
    finally:
        # Exhaust the generator to ensure close logic fires
        try:
            next(db_gen)
        except StopIteration:
            pass


@grievance_router.post("/submit", status_code=status.HTTP_201_CREATED)
def submit_grievance(payload: GrievanceSubmission):
    """Zero-knowledge drop box. Blindly commits encrypted ciphertext payload to storage."""
    db_gen = get_grievance_db()
    conn = next(db_gen)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO grievance_matrix (grievance_id, encrypted_message) VALUES (?, ?)",
            (payload.grievance_id, payload.encrypted_message)
        )
        conn.commit()
        return {"status": "Matrixed", "detail": "Secure anonymous drop complete."}
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, 
            detail="Tracking key collision identifier already processed."
        )
    finally:
        try:
            next(db_gen)
        except StopIteration:
            pass


@grievance_router.get("/admin/tickets")
def get_all_tickets():
    """Fetches all encrypted grievances for the admin dashboard."""
    db_gen = get_grievance_db()
    conn = next(db_gen)
    try:
        cursor = conn.cursor()
        # Fetching everything. In production, you'd add pagination here.
        cursor.execute("SELECT grievance_id, encrypted_message, encrypted_response, created_date FROM grievance_matrix ORDER BY created_date DESC")
        rows = cursor.fetchall()
        
        return [dict(row) for row in rows]
    finally:
        try:
            next(db_gen)
        except StopIteration:
            pass


class GrievanceReply(BaseModel):
    grievance_id: str
    encrypted_response: str

# --- ENDPOINT 1: Admin Submits Reply ---
@grievance_router.post("/admin/reply")
def submit_admin_reply(payload: GrievanceReply):
    """Saves the encrypted response from the admin back to the database."""
    db_gen = get_grievance_db()
    conn = next(db_gen)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE grievance_matrix SET encrypted_response = ? WHERE grievance_id = ?",
            (payload.encrypted_response, payload.grievance_id)
        )
        conn.commit()
        return {"status": "success", "message": "Secure reply matrixed."}
    finally:
        try:
            next(db_gen)
        except StopIteration:
            pass

# --- ENDPOINT 2: Student Checks Status ---
@grievance_router.get("/status/{grievance_id}")
def check_ticket_status(grievance_id: str):
    """Allows a student's browser to anonymously poll for updates."""
    db_gen = get_grievance_db()
    conn = next(db_gen)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT encrypted_response, created_date FROM grievance_matrix WHERE grievance_id = ?",
            (grievance_id,)
        )
        row = cursor.fetchone()
        
        if not row:
            raise HTTPException(status_code=404, detail="Ticket not found.")
            
        return {
            "grievance_id": grievance_id,
            "created_date": row["created_date"],
            "encrypted_response": row["encrypted_response"],
            "status": "Resolved/Replied" if row["encrypted_response"] else "Pending Review"
        }
    finally:
        try:
            next(db_gen)
        except StopIteration:
            pass


class StudentReply(BaseModel):
    grievance_id: str
    encrypted_message: str

@grievance_router.post("/student/reply", status_code=status.HTTP_200_OK)
def student_append_reply(payload: StudentReply):
    """Allows the student to update their side of the chat matrix."""
    db_gen = get_grievance_db()
    conn = next(db_gen)
    try:
        cursor = conn.cursor()
        # Overwrite the student's message block with the newly appended encrypted chat thread
        cursor.execute(
            "UPDATE grievance_matrix SET encrypted_message = ? WHERE grievance_id = ?",
            (payload.encrypted_message, payload.grievance_id)
        )
        conn.commit()
        return {"status": "Matrixed", "detail": "Secure follow-up matrixed."}
    finally:
        try:
            next(db_gen)
        except StopIteration:
            pass