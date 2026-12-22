from datetime import datetime
from typing import TYPE_CHECKING
from sqlalchemy import Integer, String, DateTime, func, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.database import Base

# Imported only for IDE type-checking (False at runtime, so no circular import crash).
if TYPE_CHECKING:
    from src.models.onboarding_task_model import OnboardingTask


class Candidate(Base):
    __tablename__ = "candidates"

    # Mapped[...] sets Python type (and NOT NULL unless '| None'); mapped_column sets DB constraints.
    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    first_name: Mapped[str] = mapped_column(String(50), nullable=False)

    middle_name: Mapped[str | None] = mapped_column(String(50), nullable=True)

    last_name: Mapped[str] = mapped_column(String(50), nullable=False)

    # UNIQUE constraint enforces duplicate email detection at Postgres level (raises IntegrityError -> 409).
    email: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)

    role: Mapped[str] = mapped_column(String(80), nullable=False)

    department: Mapped[str] = mapped_column(String(50), nullable=False)

    status: Mapped[str] = mapped_column(String(20), default="INVITED", nullable=False)


    created_by_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("employees.id", ondelete="SET NULL"),
        nullable=True 
    )

    # server_default=func.now() delegates initial timestamp to Postgres DEFAULT NOW().
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # onupdate=func.now() lets SQLAlchemy refresh updated_at automatically on every row UPDATE.
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationship = fakt Python madhe candidate.tasks list direct access karayla (DB table madhe column banat nahi).
    # back_populates="candidate" mhanje OnboardingTask class madhla 'candidate' attribute (table name nahi).
    tasks: Mapped[list["OnboardingTask"]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan"  # Python madhe candidate remove kela tar tyache tasks pan auto delete hotat.
    )