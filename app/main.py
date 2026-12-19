# app/main.py
from fastapi import FastAPI, Depends
from dotenv import load_dotenv
from sqlalchemy.orm import Session
from . import models
from .database import engine, get_db
from .modules.attendance.router import router as attendance_router
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.modules.canteen.router import router as canteen_router
from pydantic import BaseModel
from fastapi.staticfiles import StaticFiles
from app.database import Base, engine
from fastapi import Request
from fastapi.responses import JSONResponse
from app.database import Base, engine
from app import models



Base.metadata.create_all(bind=engine)
# UPDATED GRIEVANCE MODULE IMPORTS
from app.modules.grievance.database import init_grievance_module
from app.modules.grievance.route import grievance_router

# EXPLICIT IMPORTS: grabbing the 'router' variable from inside the 'router.py' files
from .modules.auth.router import router as auth_router
from .modules.academic.router import router as academic_router
from .modules.prabandhan_ai.route import route as prabandhan_ai



load_dotenv()
# Create the database tables for core
models.Base.metadata.create_all(bind=engine)

# INITIALIZE THE ZERO-KNOWLEDGE DATABASE FILE
init_grievance_module()


app = FastAPI(
    title="Samarth Central Portal API",
    version="0.1.0",debug=True
)

Base.metadata.create_all(bind=engine)

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": f"{type(exc).__name__}: {str(exc)}"}
    )
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allows any frontend to connect (good for local testing)
    allow_credentials=True,
    allow_methods=["*"], # Allows GET, POST, etc.
    allow_headers=["*"], 
)




# Plug in the routers
app.include_router(auth_router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(academic_router, prefix="/api/v1/academic", tags=["Academic Operations"])
app.include_router(attendance_router, prefix="/api/v1/attendance", tags=["Attendance System"])
app.include_router(prabandhan_ai,prefix="/api/v1/prabandhan_ai",tags=["wellness_system"])

# REGISTER THE ZERO-KNOWLEDGE MODULE ROUTER
app.include_router(grievance_router, prefix="/api/v1/grievance", tags=["Grievance Matrix"])

# Mount the completely separate Canteen App!
app.include_router(
    canteen_router, 
    prefix="/api/v1/canteen",  
    tags=["Canteen"]
)

# NOTE: Fixed duplicate root handlers and path mounting prioritization
@app.get("/api/v1/status")
def read_root():
    return {
        "status": "online",
        "system": "Samarth Central Portal",
        "message": "Core API is running successfully."
    }


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": f"{type(exc).__name__}: {str(exc)}"}
    )

    

@app.get("/users/count")
def count_users(db: Session = Depends(get_db)):
    user_count = db.query(models.User).count()
    return {"total_registered_users": user_count}

from fastapi.responses import FileResponse

@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return FileResponse("frontend/image_7f8242.jpg")

# Frontend static asset mount positioned at the bottom so it doesn't mask API routes
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")




app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")