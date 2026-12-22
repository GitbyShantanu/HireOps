from datetime import datetime
from typing import TYPE_CHECKING
from sqlalchemy import Integer, ForeignKey, String, Boolean, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.database import Base 

# Imported only for IDE type-checking (False at runtime, so no circular import crash).
if TYPE_CHECKING:
    from src.models.candidate_model import Candidate

class OnboardingTask(Base):
    __tablename__ = "onboarding_tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    candidate_id: Mapped[int] = mapped_column(
        Integer, 
        ForeignKey("candidates.id", ondelete="CASCADE"),
        nullable=False
    )

    title: Mapped[str] = mapped_column(String(120), nullable=False) 

    is_done: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    updated_by_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("employees.id", ondelete="SET NULL"),
        nullable=True 
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True  
    )

    # Relationship = fakt Python madhe task.candidate direct access karayla (DB table madhe column banat nahi).
    # back_populates="tasks" mhanje Candidate class madhla 'tasks' attribute (table name nahi), donhi sides sync thevayla.
    candidate: Mapped["Candidate"] = relationship(
        back_populates="tasks"
    )
