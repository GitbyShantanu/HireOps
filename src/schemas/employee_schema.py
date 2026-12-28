from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from src.schemas.candidate_schema import CandidateDepartment, clean_email, clean_name


EmployeeRole = Literal["HR_ADMIN", "MANAGER"]


class EmployeeCreate(BaseModel):
    name: str = Field(min_length=3, max_length=80)
    email: EmailStr = Field(min_length=5, max_length=120)
    # Accept plain password in API input (max 72 for bcrypt); backend hashes it into password_hash.
    password: str = Field(min_length=8, max_length=72)
    role: EmployeeRole
    department: CandidateDepartment

    @field_validator("name", mode="before")
    @classmethod
    def normalize_name(cls, value):
        return clean_name(value)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value):
        return clean_email(value)


class EmployeeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True) 

    id: int 
    name: str 
    email: EmailStr
    role: EmployeeRole
    department: CandidateDepartment
    created_at: datetime 


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
