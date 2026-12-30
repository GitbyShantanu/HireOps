import os
import logging
from dotenv import load_dotenv

from fastapi import FastAPI, Depends, status, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.routers.candidates import candidate_router
from src.routers.auth import auth_router
from src.routers.employees import emp_router
from src.routers.tasks import task_router
from src.database import get_db
from src.config.logger import setup_logging

from sqlalchemy.orm import Session
from sqlalchemy import text

# Configure root logger before table creation and routes execute. 
setup_logging() 
logger = logging.getLogger(__name__) 
logger.info("Starting HireOps .....")


load_dotenv()
frontend_url = os.getenv("FRONTEND_URL", "http://localhost:5173")


app = FastAPI(
    title="HireOps",
    description="Employee Onboarding Management System"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[frontend_url],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Catches only unhandled non-HTTP crashes (401/403/404/409/422 still use FastAPI's built-in handlers).
@app.exception_handler(Exception)
def global_exception_handler(request: Request, exc: Exception):
    logger.error("Unhandled error | method=%s path=%s", (request.method, request.url.path), exc_info=exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Something went wrong. Please try again."},
    )


@app.get("/")
def home():
    return {
        "name": "HireOps",
        "description": "Employee Onboarding Management System"
    }


@app.get("/health", status_code=status.HTTP_200_OK) 
def health_check(db: Session = Depends(get_db)): 
    db.execute(text("SELECT 1"))  # SQLAlchemy 2.0 requires text() for raw SQL strings.
    return {"status":"ok", "database": "connected"} 


app.include_router(candidate_router)
app.include_router(auth_router) 
app.include_router(emp_router)
app.include_router(task_router)