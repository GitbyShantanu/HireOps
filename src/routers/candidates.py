from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends, status, HTTPException, Query
from src.database import get_db
from src.schemas.candidate_schema import CandidateCreate, CandidateStatus, CandidateUpdate, CandidatePatch, CandidateResponse
from src.models.candidate_model import Candidate


candidate_router = APIRouter(prefix="/candidates", tags=["Candidates"]) 


@candidate_router.post(
    "/",
    response_model=CandidateResponse,
    status_code=status.HTTP_201_CREATED
)
def create_candidate(new_candidate: CandidateCreate, db: Session = Depends(get_db)):
    try: 
        db_candidate = Candidate(**new_candidate.model_dump()) 
        db.add(db_candidate)  
        db.commit() 
        db.refresh(db_candidate) 
        return db_candidate
    
    except IntegrityError:
        db.rollback() 
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Candidate with this {new_candidate.email} already exists")
    
    except SQLAlchemyError:
        db.rollback() 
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
    
    stmt = (
        select(Candidate)
        .order_by(Candidate.id.asc()) 
        .limit(limit)
        .offset(offset) 
    )

    result = db.execute(stmt).scalars().all() 
    return result 


@candidate_router.get(
    "/{candidate_id}",
    response_model=CandidateResponse,
    status_code=status.HTTP_200_OK 
)
def get_candidate_by_id(candidate_id: int, db: Session = Depends(get_db)):
    stmt = select(Candidate).where(Candidate.id == candidate_id) 
    db_candidate = db.execute(stmt).scalar_one_or_none()
    
    if db_candidate is None:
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
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Candidate with id {candidate_id} not found") 

        update_dict = updated_candidate.model_dump()

        for key, value in update_dict.items():
            setattr(db_candidate, key, value) 
        
        db.commit()
        db.refresh(db_candidate)
        return db_candidate

    except IntegrityError:
        db.rollback() 
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Candidate with this {updated_candidate.email} already exists")
    
    except SQLAlchemyError:
        db.rollback() 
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
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Candidate with id {candidate_id} not found") 

        update_dict = updated_candidate.model_dump(exclude_unset=True, exclude_none=True)
            
        for key, value in update_dict.items():
            setattr(db_candidate, key, value) 
        
        db.commit()
        db.refresh(db_candidate)
        return db_candidate

    except IntegrityError:
        db.rollback() 
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Candidate with this {updated_candidate.email} already exists")
    
    except SQLAlchemyError:
        db.rollback() 
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR) 


@candidate_router.delete("/{candidate_id}", status_code=status.HTTP_204_NO_CONTENT) 
def delete_candidate_by_id(candidate_id: int, db: Session = Depends(get_db)):
    try: 

        stmt = select(Candidate).where(Candidate.id == candidate_id) 
        db_candidate = db.execute(stmt).scalar_one_or_none()
        
        if db_candidate is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Candidate with id {candidate_id} not found") 
        
        db.delete(db_candidate)
        db.commit()
    
    except SQLAlchemyError:
        db.rollback() 
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR) 
