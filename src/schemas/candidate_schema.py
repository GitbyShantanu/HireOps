from typing import Literal
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict, EmailStr, field_validator
from src.schemas.task_schema import OnboardingTaskResponse


CandidateStatus = Literal["INVITED", "DOCS_PENDING", "VERIFYING", "COMPLETED"]
CandidateDepartment = Literal["Engineering", "Product", "HR", "Sales", "Operations"]
CandidateRole = Literal[
    "SDE",
    "Backend Engineer",
    "Frontend Engineer",
    "Full-Stack Engineer",
    "AI Engineer",
    "QA Engineer",
    "Product Manager",
    "UI Designer",
    "HR Specialist",
    "Talent Partner",
]


def clean_name(value):
    if not isinstance(value, str):
        return value # if value is not str, return as-it-is. It will give 422. 
    return value.strip().title() 


def clean_middle_name(value):
    if not isinstance(value, str):
        return value
    cleaned = value.strip()
    if cleaned == "":
        return None  # Blank optional middle_name stores NULL instead of failing min_length=1.
    return cleaned.title()


def clean_email(value):
    if not isinstance(value, str):
        return value
    return value.strip().lower()


class CandidateCreate(BaseModel):
    first_name: str = Field(min_length=2, max_length=50)
    middle_name: str | None = Field(default=None, min_length=1, max_length=50)
    last_name: str = Field(min_length=2, max_length=50)
    email: EmailStr = Field(min_length=5, max_length=120)
    role: CandidateRole
    department: CandidateDepartment

    # mode="before" runs before type/Field checks so spaces-only strings fail min_length and emails lowercase before EmailStr.
    @field_validator("first_name", "last_name", mode="before")
    @classmethod
    def normalize_names(cls, value):
        return clean_name(value)

    @field_validator("middle_name", mode="before")
    @classmethod
    def check_middle_name(cls, value):
        return clean_middle_name(value)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value):
        return clean_email(value)


# Inherits all 6 fields and validators from CandidateCreate.
class CandidateUpdate(CandidateCreate):
    status: CandidateStatus


class CandidatePatch(BaseModel):
    first_name: str | None = Field(default=None, min_length=2, max_length=50)
    middle_name: str | None = Field(default=None, min_length=1, max_length=50)
    last_name: str | None = Field(default=None, min_length=2, max_length=50)
    email: EmailStr | None = Field(default=None, min_length=5, max_length=120)
    role: CandidateRole | None = None
    department: CandidateDepartment | None = None
    status: CandidateStatus | None = None

    @field_validator("first_name", "last_name", mode="before")
    @classmethod
    def normalize_names(cls, value):
        return clean_name(value)

    @field_validator("middle_name", mode="before")
    @classmethod
    def check_middle_name(cls, value):
        return clean_middle_name(value)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value):
        return clean_email(value)


class CandidateResponse(BaseModel):
    # Allows Pydantic to read SQLAlchemy ORM attributes (candidate.id) instead of expecting a dict.
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    middle_name: str | None
    last_name: str
    email: EmailStr
    role: CandidateRole
    department: CandidateDepartment
    status: CandidateStatus
    created_by_id: int | None 
    tasks: list[OnboardingTaskResponse] = []  # Candidate che 0 tasks asel kinva field missing asel tar crash n hota default [] yete (Pydantic pratyek object la fresh list copy deto).
    created_at: datetime
    updated_at: datetime


# Response schema for the list of candidates
# The list of candidates is paginated, so we need to include the pagination metadata. 
class CandidateListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[CandidateResponse]