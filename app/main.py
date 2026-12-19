from dotenv import load_dotenv
load_dotenv()  # MUST be first so env vars exist before DB/Groq clients initialize

from fastapi import FastAPI, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from . import models

# Import all routers (also ensures any module-specific SQLAlchemy models register)
from .modules.auth.router import router as auth_router
from .modules.academic.router import router as academic_router
from .modules.attendance.router import router as attendance_router
from .modules.prabandhan_ai.route import route as prabandhan_ai
from .modules.canteen.router import router as canteen_router
from .modules.grievance.database import init_grievance_module
from .modules.grievance.route import grievance_router

# Optional: uncomment if you added app/modules/iot_demo/router.py
# from .modules.iot_demo.router import router as iot_demo_router

# Create all database tables once, after all models are imported
Base.metadata.create_all(bind=engine)
init_grievance_module()

app = FastAPI(
    title="Samarth Central Portal API",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": f"{type(exc).__name__}: {str(exc)}"}
    )

# Plug in all API routers
app.include_router(auth_router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(academic_router, prefix="/api/v1/academic", tags=["Academic Operations"])
app.include_router(attendance_router, prefix="/api/v1/attendance", tags=["Attendance System"])
app.include_router(prabandhan_ai, prefix="/api/v1/prabandhan_ai", tags=["Prabandhan AI"])
app.include_router(grievance_router, prefix="/api/v1/grievance", tags=["Grievance Matrix"])
app.include_router(canteen_router, prefix="/api/v1/canteen", tags=["Canteen"])
# app.include_router(iot_demo_router)

@app.get("/api/v1/status")
def read_root():
    return {
        "status": "online",
        "system": "Samarth Central Portal",
        "message": "Core API is running successfully."
    }

@app.get("/users/count")
def count_users(db: Session = Depends(get_db)):
    user_count = db.query(models.User).count()
    return {"total_registered_users": user_count}

@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return FileResponse("frontend/image_7f8242.jpg")

# Mount frontend ONCE at the very bottom
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")