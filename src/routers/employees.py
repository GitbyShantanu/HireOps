from sqlalchemy import select
import logging
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from src.database import get_db
from sqlalchemy.orm import Session
from fastapi import APIRouter, status, Depends, HTTPException
from src.schemas.employee_schema import EmployeeCreate, EmployeeResponse
from src.models.employee_model import Employee 
from src.security import require_role, hash_password

logger = logging.getLogger(__name__) 
emp_router = APIRouter(prefix="/employees", tags=["Employees"])


@emp_router.post(
    "/",
    response_model=EmployeeResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_employee(
    new_emp: EmployeeCreate,
    db: Session = Depends(get_db),
    current_user: Employee = Depends(require_role(["HR_ADMIN"])) 
):
    try:
        db_emp = Employee(
            name = new_emp.name,
            email = new_emp.email.strip().lower(),
            password_hash = hash_password(new_emp.password),
            role = new_emp.role,
            department = new_emp.department 
        )
        
        db.add(db_emp) 
        db.commit() 
        db.refresh(db_emp) 
        logger.info("Employee created | id=%s", db_emp.id) 
        return db_emp
    
    except IntegrityError:
        db.rollback() 
        logger.warning("Duplicate email conflict | email=%s", new_emp.email)
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Employee with this email {new_emp.email} already exists") 
    
    except SQLAlchemyError:
        db.rollback()
        logger.exception("DB error while creating employee | email=%s", new_emp.email)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to create employee")


@emp_router.get(
    "/",
    response_model=list[EmployeeResponse],
    status_code=status.HTTP_200_OK    
)
def get_all_employees(
    db: Session = Depends(get_db),
    current_user: Employee = Depends(require_role(["HR_ADMIN"])) 
):
    stmt = select(Employee).order_by(Employee.id.asc())
    employees = db.execute(stmt).scalars().all()
    return employees
