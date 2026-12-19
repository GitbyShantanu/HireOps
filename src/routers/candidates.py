import logging
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends, status, HTTPException, Query
from src.database import get_db
from src.schemas.candidate_schema import CandidateCreate, CandidateStatus, CandidateUpdate, CandidatePatch, CandidateResponse
from src.models.candidate_model import Candidate


# Module-named logger tags logs with 'src.routers.candidates' and propagates up to root handlers.
logger = logging.getLogger(__name__)
candidate_router = APIRouter(prefix="/candidates", tags=["Candidates"]) 


@candidate_router.post(
    "/",
    response_model=CandidateResponse,
    status_code=status.HTTP_201_CREATED
)
def create_candidate(new_candidate: CandidateCreate, db: Session = Depends(get_db)):
    try: 
        db_candidate = Candidate(**new_candidate.model_dump()) 
        # Stage in session -> commit INSERT to Postgres (generates id/timestamps) -> refresh loads DB defaults back.
        db.add(db_candidate)  
        db.commit() 
        db.refresh(db_candidate) 
        logger.info("Candidate created | id=%s", db_candidate.id) 
        return db_candidate
    
    # Catch IntegrityError BEFORE SQLAlchemyError (it is a subclass; otherwise 409 gets swallowed as 500).
    except IntegrityError:
        db.rollback() 
        logger.warning("Duplicate email conflict | email=%s", new_candidate.email) 
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Candidate with this {new_candidate.email} already exists")
    
    except SQLAlchemyError:
        db.rollback() 
        # logger.exception logs at ERROR level(40) AND automatically attaches the full Python/SQL traceback.
        logger.exception("DB error creating candidate | email=%s", new_candidate.email)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to create candidate") 
    

@candidate_router.get(
    "/",
    response_model=list[CandidateResponse],
    status_code=status.HTTP_200_OK
)
def get_all_candidates(
    limit: int = Query(default=10, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db)
):
    
    # Always order_by before limit/offset so pagination stays deterministic across pages.
    stmt = (
        select(Candidate)
        .order_by(Candidate.id.asc()) 
        .limit(limit)
        .offset(offset) 
    )

    # scalars() unwraps 1-element Row tuples into Candidate ORM objects.
    result = db.execute(stmt).scalars().all() 
    return result 


@candidate_router.get(
    "/{candidate_id}",
    response_model=CandidateResponse,
    status_code=status.HTTP_200_OK 
)
def get_candidate_by_id(candidate_id: int, db: Session = Depends(get_db)):
    stmt = select(Candidate).where(Candidate.id == candidate_id) 
    # Returns matching Candidate or None; raises if >1 row matches (safe for unique PK lookup).
    db_candidate = db.execute(stmt).scalar_one_or_none()
    
    if db_candidate is None:
        logger.warning("Candidate not found | id=%s", candidate_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Candidate with id {candidate_id} not found") 
    
    return db_candidate


@candidate_router.put(
    "/{candidate_id}",
    response_model=CandidateResponse,
    status_code=status.HTTP_200_OK
)
def update_candidate(
    candidate_id: int, 
    updated_candidate: CandidateUpdate, 
    db: Session = Depends(get_db)
):
    try: 
        stmt = select(Candidate).where(Candidate.id == candidate_id) 
        db_candidate = db.execute(stmt).scalar_one_or_none()
        
        if db_candidate is None:
            logger.warning("Candidate not found | id=%s", candidate_id)
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Candidate with id {candidate_id} not found")

        # Mutate the tracked ORM row in place so SQLAlchemy emits an UPDATE on commit.
        update_dict = updated_candidate.model_dump()

        for key, value in update_dict.items():
            setattr(db_candidate, key, value) 
        
        db.commit()
        db.refresh(db_candidate)
        logger.info("Candidate updated | id=%s", candidate_id)  
        return db_candidate

    except IntegrityError:
        db.rollback() 
        logger.warning("Duplicate email conflict | id=%s, email=%s", candidate_id, updated_candidate.email) 
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Candidate with this {updated_candidate.email} already exists")
    
    except SQLAlchemyError:
        db.rollback() 
        logger.exception("DB error updating candidate | id=%s", candidate_id)  
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR) 


@candidate_router.patch(
    "/{candidate_id}",
    response_model=CandidateResponse,
    status_code=status.HTTP_200_OK
)
def partial_update_candidate(
    candidate_id: int, 
    updated_candidate: CandidatePatch, 
    db: Session = Depends(get_db)
):
    try: 
        stmt = select(Candidate).where(Candidate.id == candidate_id) 
        db_candidate = db.execute(stmt).scalar_one_or_none()
        
        if db_candidate is None:
            logger.warning("Candidate not found | id=%s", candidate_id)
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Candidate with id {candidate_id} not found") 

        # exclude_unset skips omitted JSON fields; exclude_none keeps explicit nulls from overwriting NOT NULL columns.
        update_dict = updated_candidate.model_dump(exclude_unset=True, exclude_none=True)
            
        for key, value in update_dict.items():
            setattr(db_candidate, key, value) 
        
        db.commit()
        db.refresh(db_candidate)
        logger.info("Candidate patched | id=%s", db_candidate.id) 
        return db_candidate

    except IntegrityError:
        db.rollback() 
        logger.warning("Duplicate email conflict | id=%s, email=%s", candidate_id, updated_candidate.email) 
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Candidate with this {updated_candidate.email} already exists")
    
    except SQLAlchemyError:
        db.rollback()
        logger.exception("DB error patching candidate | id=%s", candidate_id)  
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR) 


@candidate_router.delete("/{candidate_id}", status_code=status.HTTP_204_NO_CONTENT) 
def delete_candidate_by_id(candidate_id: int, db: Session = Depends(get_db)):
    try: 
        stmt = select(Candidate).where(Candidate.id == candidate_id) 
        db_candidate = db.execute(stmt).scalar_one_or_none()
        
        if db_candidate is None:
            logger.warning("Candidate not found | id=%s", candidate_id)
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Candidate with id {candidate_id} not found") 
        
        db.delete(db_candidate)
        db.commit()
        logger.info("Candidate deleted | id=%s", candidate_id)
    
    except SQLAlchemyError:
        db.rollback() 
        logger.exception("DB error deleting candidate | id=%s", candidate_id) 
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR) 
