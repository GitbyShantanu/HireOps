import logging
from fastapi import FastAPI, Depends, status

from src.routers.candidates import candidate_router
from src.database import Base, engine, get_db
from src.models import candidate_model  # Import model so SQLAlchemy registers Candidate in Base.metadata before create_all() runs.
from src.config.logger import setup_logging

from sqlalchemy.orm import Session
from sqlalchemy import text

# Configure root logger before table creation and routes execute. 
setup_logging() 
logger = logging.getLogger(__name__) 
logger.info("Starting HireOps .....")

# Create database tables that do not exist yet.
Base.metadata.create_all(bind=engine) 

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

