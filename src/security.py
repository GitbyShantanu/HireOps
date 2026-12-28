from src.models.employee_model import Employee
from sqlalchemy import select
from typing import Any
from jwt import PyJWTError
from src.database import get_db
from sqlalchemy.orm import Session
from fastapi.security.oauth2 import OAuth2PasswordBearer
from fastapi import Depends, HTTPException, status
import jwt
from datetime import datetime, timezone, timedelta
import os 
import bcrypt
from dotenv import load_dotenv

load_dotenv() 

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY") 
if not JWT_SECRET_KEY:
    raise ValueError("JWT_SECRET_KEY is missing in .env") 

JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60")) 


def hash_password(plain_password: str):
    # bcrypt requires raw UTF-8 bytes, not Python str.
    pw_bytes = plain_password.encode("utf-8")    
    
    # gensalt() generates a unique random salt (default 12 rounds); stored inside hash.
    hashed_bytes = bcrypt.hashpw(pw_bytes, bcrypt.gensalt()) 

    # Decode back to str so PostgreSQL String(255) column stores it cleanly.
    return hashed_bytes.decode('utf-8')
    

def verify_password(plain_password: str, stored_hash: str): 
    pw_bytes = plain_password.encode("utf-8")
    if len(pw_bytes) > 72:  # Guard against bcrypt's 72-byte limit (bcrypt 5.x raises ValueError if exceeded).
        return False

    # Compare provided plain password with stored hash. bcrypt handles salt internally.
    return bcrypt.checkpw(pw_bytes, stored_hash.encode('utf-8')) # stored hash is str. Convert it to bytes by encode utf-8. 


def create_access_token(payload: dict):
    # Copy dict so adding "exp" does not mutate caller's original payload. 
    token_payload = payload.copy()

    # datetime.now(timezone.utc) = current UTC time; timedelta(...) = duration gap to add.
    expire_at = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES) 
    token_payload.update({"exp": expire_at}) 

    # PyJWT builds all 3 dot-separated parts automatically: <Base64Url header>.<Base64Url payload>.<HMAC-SHA256 signature>.
    # Header ({"alg": "HS256", "typ": "JWT"}) is created from algorithm; signature uses HMAC-SHA256(Base64Url(header + payload + JWT_SECRET_KEY)). 
    encoded_jwt: str = jwt.encode(token_payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM) 
    return encoded_jwt


# Request Header madhun "Authorization: Bearer <token>" extract karto (nasel tar lagech 401 deto) ani Swagger UI Authorize button /auth/login shi jodto.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login") 


# Guard: Token ahe ka? Valid aahe ka? Employee DB madhe active aahe na?
def get_current_employee(  
    token: str = Depends(oauth2_scheme), 
    db: Session = Depends(get_db)
):

    # Token missing, expired, tampered, kinva deleted staff asel tar haach 401 error raise hoto.
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        # JWT_SECRET_KEY ne signature + "exp" expiry validate karto.
        # algorithms=[JWT_ALGORITHM] list madhe dene garjeche aahe, nahitar "alg: none" bypass attack hou shakto.
        payload: dict[str, Any] = jwt.decode(jwt=token, key=JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])

        # Token madhlya "sub" (subject) madhe employee.id string format madhe asato -> int madhe convert karto.
        sub = payload.get("sub") 
        if sub is None:
            raise credentials_exception 
        employee_id: int = int(sub) 

    except (PyJWTError, ValueError):
        raise credentials_exception

    # DB madhun live check: jar employee delete/fire zala asel ani token azun expire nasel zala tari lagech 401 milto.
    stmt = select(Employee).where(Employee.id == employee_id) 
    db_employee = db.execute(stmt).scalar_one_or_none()
    if db_employee is None:
        raise credentials_exception 

    return db_employee


# Role-based access control (RBAC) dependency factory for FastAPI Depends().
def require_role(allowed_roles: list[str]):
    # Server start hotana require_role(["HR_ADMIN"]) fakt ekda chalto ani aatla role_checker function return karto (run nahi karat).
    def role_checker(current_user: Employee = Depends(get_current_employee)):
        # Request aalyavar FastAPI role_checker run karto: role allowed nasel tar 403 Forbidden, asel tar Employee return.
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return current_user

    return role_checker


# ==============================================================================
# END-TO-END CHAIN CALLING SUMMARY (Kon Kothe, Kadhi & Kasa Call Karto?)
# ==============================================================================
# Route madhe caller asa asato (e.g. src/routers/candidates.py):
#   def create_candidate(..., current_user: Employee = Depends(require_role(["HR_ADMIN"]))):
#
# 1) SERVER START HOTANA (uvicorn boot time — azun ek pan HTTP request aaleli nahi):
#    - Python Depends(require_role(["HR_ADMIN"])) vachto ani require_role(["HR_ADMIN"]) 1 daach call karto.
#    - require_role fakt allowed_roles = ["HR_ADMIN"] lakshat thevto ani aatla `role_checker` function return karto (chalavat nahi).
#    - FastAPI route sobat `Depends(role_checker)` save karun thevto.
#
# 2) ASLI HTTP REQUEST AALYAVAR (e.g. Amit [MANAGER] pathavto POST /candidates/ with "Authorization: Bearer <jwt>"):
#    FastAPI swataha khalun-var dependency chain chalavto (apan manually kahi call karat nahi):
#      Step A -> `oauth2_scheme`: Header madhun "Bearer " kadhun raw JWT string deto. (Header missing/galat -> lagech 401)
#      Step B -> `get_db`: PostgreSQL Session `db` open karun deto.
#      Step C -> `get_current_employee(token, db)`: JWT signature + expiry check karto, `sub` -> int employee_id kadhto,
#                ani DB madhun live `Employee` row fetch karto. (Kuthahi fail -> 401) -> Returns: `Employee` object (Amit).
#      Step D -> `role_checker(current_user=Amit)`: Check karto `Amit.role` (`"MANAGER"`) in `["HR_ADMIN"]`?
#                - Nasel -> lagech `403 Forbidden` raise hoto (create_candidate chi 1 line hi run hot nahi!).
#                - Asel (e.g. Priya `HR_ADMIN`) -> Returns: `current_user` (Priya `Employee` object), jo route aat vaparu shakto!
# ==============================================================================