from src.routers.employees import emp_router
import logging
from fastapi import FastAPI, Depends, status

from src.routers.candidates import candidate_router
from src.routers.auth import auth_router
from src.routers.tasks import task_router
from src.database import get_db
from src.config.logger import setup_logging

from sqlalchemy.orm import Session
from sqlalchemy import text

# Configure root logger before table creation and routes execute. 
setup_logging() 
logger = logging.getLogger(__name__) 
logger.info("Starting HireOps .....")


app = FastAPI(
    title="HireOps",
    description="Employee Onboarding Management System"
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