from typing import Any
import logging
from sqlalchemy import select, func 
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session, selectinload
from fastapi import APIRouter, Depends, status, HTTPException, Query
from src.database import get_db
from src.schemas.candidate_schema import CandidateCreate, CandidateStatus, CandidatePatch, CandidateResponse, CandidateDepartment, CandidateListResponse
from src.models.candidate_model import Candidate
from src.models.employee_model import Employee
from src.models.onboarding_task_model import OnboardingTask
from src.security import require_role, get_current_employee


# Module-named logger tags logs with 'src.routers.candidates' and propagates up to root handlers.
logger = logging.getLogger(__name__)
candidate_router = APIRouter(prefix="/candidates", tags=["Candidates"]) 

DEFAULT_TASK_TITLES = [
    "Verify ID docs & signed offer",
    "Create work email & tool accounts",
    "Assign laptop & mentor",
]


@candidate_router.post(
    "/",
    response_model=CandidateResponse,
    status_code=status.HTTP_201_CREATED
)
def create_candidate(
    new_candidate: CandidateCreate, 
    db: Session = Depends(get_db),
    current_user : Employee = Depends(require_role(["HR_ADMIN"]))
):
    try: 
        db_candidate = Candidate(
            **new_candidate.model_dump(),
            created_by_id = current_user.id
        ) 

        # Stage candidate -> flush to get db_candidate.id -> stage 3 tasks -> commit all together -> refresh DB defaults.
        db.add(db_candidate)
        db.flush()  # Sends INSERT inside current transaction so db_candidate.id is generated (no commit yet).

        for title in DEFAULT_TASK_TITLES:
            task = OnboardingTask(
                candidate_id=db_candidate.id,
                title=title
            )
            db.add(task)

        # Commits candidate + all 3 tasks together (ACID).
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
    response_model=CandidateListResponse,
    status_code=status.HTTP_200_OK
)
def get_all_candidates(
    limit: int = Query(default=10, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    # alias="status" keeps URL as ?status=... without shadowing FastAPI's imported `status` module.
    status_filter: CandidateStatus | None = Query(default=None, alias="status"),
    department: CandidateDepartment | None = Query(default=None),
    db: Session = Depends(get_db),
    # Both HR_ADMIN and MANAGER can call this route, so use get_current_employee (token + DB check) instead of require_role.
    current_user: Employee = Depends(get_current_employee)
):
    
    # Query 1: Fetch the actual candidate rows (+ their tasks in 1 extra query, avoiding N+1).
    stmt = select(Candidate).options(selectinload(Candidate.tasks))
    # Query 2: Count all matching candidates (without limit/offset) so frontend knows total pages.
    count_stmt = select(func.count()).select_from(Candidate)

    # MANAGER la tyachya department purta lock karto (?department= ignore hoto);
    # fakt HR_ADMIN elif madhe jaun ?department= filter lau shakto.
    if current_user.role == "MANAGER":
        stmt = stmt.where(Candidate.department == current_user.department)
        count_stmt = count_stmt.where(Candidate.department == current_user.department)    
        
    elif department is not None:  # Only HR_ADMIN sathi (URL madhla optional ?department= filter).
        stmt = stmt.where(Candidate.department == department)
        count_stmt = count_stmt.where(Candidate.department == department) 

    # Separate `if` for status (different column): HR_ADMIN ani MANAGER doghehi ?status= sobat department vapru shaktat.
    if status_filter is not None:
        stmt = stmt.where(Candidate.status == status_filter)
        count_stmt = count_stmt.where(Candidate.status == status_filter)
    
    # Donhi queries madhe same WHERE laglyavar adhi total kadhto (ithe LIMIT nahi tyamule page-size nahi, real total yeto).
    total_candidates = db.execute(count_stmt).scalar_one()  # Ekach int (e.g. 9 ya 0) milto.

    # Page ghetana adhi sort (order_by) mag limit/offset, mhanje pages madhe rows shuffle hot nahit.
    final_stmt = stmt.order_by(Candidate.id.asc()).limit(limit).offset(offset)
    
    items = db.execute(final_stmt).scalars().all() 

    return CandidateListResponse(
        total=total_candidates,
        limit=limit,
        offset=offset,
        items=items
    )


@candidate_router.get(
    "/{candidate_id}",
    response_model=CandidateResponse,
    status_code=status.HTTP_200_OK 
)
def get_candidate_by_id(
    candidate_id: int, 
    db: Session = Depends(get_db),
    current_user: Employee = Depends(get_current_employee)
):
    stmt = select(Candidate).where(Candidate.id == candidate_id) 
    # Returns matching Candidate or None; raises if >1 row matches (safe for unique PK lookup).
    db_candidate = db.execute(stmt).scalar_one_or_none()
    
    if db_candidate is None:
        logger.warning("Candidate not found | id=%s", candidate_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Candidate with id {candidate_id} not found") 
    
    # Manager cannot see candidates other than his own dept. HR-Admin can see all candidates.
    if current_user.role == "MANAGER" and db_candidate.department != current_user.department:
        logger.warning("Cross-dept access blocked | user_id=%s, candidate_id=%s", current_user.id, candidate_id) 
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="You do not have access to view candidates for this department"
        )

    return db_candidate


@candidate_router.patch(
    "/{candidate_id}",
    response_model=CandidateResponse,
    status_code=status.HTTP_200_OK
)
def partial_update_candidate(
    candidate_id: int, 
    updated_candidate: CandidatePatch, 
    db: Session = Depends(get_db),
    current_user: Employee = Depends(require_role(["HR_ADMIN"])) 
):
    try: 
        stmt = select(Candidate).where(Candidate.id == candidate_id) 
        db_candidate = db.execute(stmt).scalar_one_or_none()
        
        if db_candidate is None:
            logger.warning("Candidate not found | id=%s", candidate_id)
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Candidate with id {candidate_id} not found") 

        # exclude_unset skips omitted JSON fields; exclude_none keeps explicit nulls from overwriting NOT NULL columns.
        update_dict = updated_candidate.model_dump(exclude_unset=True, exclude_none=True)
            
        if update_dict.get("status") == "COMPLETED":
            pending_tasks_stmt = (  # Status COMPLETED karaycha asel tr sagle tasks complete pahije
                select(func.count()).select_from(OnboardingTask)
                .where(
                    OnboardingTask.candidate_id == candidate_id,
                    OnboardingTask.is_done.is_(False)
                )
            )
            pending_tasks_count = db.execute(pending_tasks_stmt).scalar_one()
            # Jar ek pan task pending asel tr error deto
            if pending_tasks_count > 0: 
                raise HTTPException( # 409 conflict la throw karel (IntegrityError yala catch karat nahi bcz HTTPException is not its subclass)
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Cannot mark candidate as completed: {pending_tasks_count} onboarding tasks are pending."
                )

        # Jar sarv tasks complete astil tr status update hoto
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
def delete_candidate_by_id(
    candidate_id: int, 
    db: Session = Depends(get_db),
    current_user: Employee = Depends(require_role(["HR_ADMIN"])) 
):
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
