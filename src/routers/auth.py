import logging
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database import get_db
from src.models.employee_model import Employee
from src.schemas.employee_schema import EmployeeResponse, TokenResponse
from src.security import create_access_token, get_current_employee, verify_password

logger = logging.getLogger(__name__)
auth_router = APIRouter(prefix="/auth", tags=["Auth"])


@auth_router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
)
def employee_login(
    # OAuth2PasswordRequestForm parses form-data (username, password) sent by Swagger's Authorize button.
    # Depends(OAuth2PasswordRequestForm) = FastAPI swataha class cha object banavto (Depends() khali thevla tari same kaam karto).
    form_data: OAuth2PasswordRequestForm = Depends(OAuth2PasswordRequestForm),
    db: Session = Depends(get_db),
):
    email = form_data.username.strip().lower() # extract email from form data and normalise it. 
    
    stmt = select(Employee).where(Employee.email == email)
    db_employee = db.execute(stmt).scalar_one_or_none()

    # Return the same generic 401 for missing email or wrong password to prevent user enumeration.
    if db_employee is None or not verify_password(plain_password=form_data.password, stored_hash=db_employee.password_hash):
        logger.warning("Failed login attempt | email=%s", email)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # PyJWT requires "sub" to be a string (RFC 7519).
    access_token = create_access_token(
        payload = {
            "sub": str(db_employee.id),
            "role": db_employee.role,
            "department": db_employee.department,
        }
    )
    logger.info("Employee logged in | id=%s | role=%s", db_employee.id, db_employee.role)
 
    # Returning the access token to Client/Swagger matching the TokenResponse schema. 
    # Swagger/Client saves the token and sends it in authorization header for subsequent requests 
    return { 
        "access_token": access_token, 
        "token_type": "bearer"
    }


# Logged-in user chi swataha chi profile return karto (URL madhe id dyavi lagat nahi; server JWT token madhun user olakhto).
# React login nantar ani page refresh (F5) var ha endpoint call karto -> name, role, department UI madhe set karayla (401 aala tar /login var pathavto).
# Managers na /employees/ var 403 milto, pan /auth/me var te swataha chi profile baghu shaktat.
@auth_router.get(
    "/me",
    response_model=EmployeeResponse,
    status_code=status.HTTP_200_OK,
)
def get_my_profile(current_user: Employee = Depends(get_current_employee)):
    # Token valid asel tar `current_user` madhe DB madhla live Employee row yeto; invalid/expired asel tar 401.
    # response_model=EmployeeResponse mule password_hash remove houn fakt safe fields JSON madhe jatat.
    return current_user