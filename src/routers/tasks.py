import logging
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from src.database import get_db
from src.models.employee_model import Employee
from src.models.onboarding_task_model import OnboardingTask
from src.schemas.task_schema import OnboardingTaskPatch, OnboardingTaskResponse
from src.security import require_role

logger = logging.getLogger(__name__)
task_router = APIRouter(prefix="/tasks", tags=["Tasks"])


@task_router.patch(
    "/{task_id}",
    response_model=OnboardingTaskResponse,
    status_code=status.HTTP_200_OK,
    name="Update Candidate Onboarding Task",
)
def patch_tasks(
    task_id: int,
    updated_task: OnboardingTaskPatch,
    db: Session = Depends(get_db),
    current_user: Employee = Depends(require_role(["MANAGER"])),
):
    try:
        stmt = select(OnboardingTask).where(OnboardingTask.id == task_id)
        db_task = db.execute(stmt).scalar_one_or_none()

        if db_task is None:
            logger.warning("Task not found | id=%s", task_id)
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Task with id {task_id} not found",
            )

        # Department check: onboarding_tasks table madhe department column nahi,
        # mhanun relationship ne parent Candidate madhun department vachto. MANAGER fakt own department madhe update karel.
        if db_task.candidate.department != current_user.department:
            logger.warning("Cross-dept task update blocked | user_id=%s task_id=%s", current_user.id, task_id)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to update tasks in this department",
            )

        # COMPLETED lock: candidate already COMPLETED asel tar task toggle band (409).
        if db_task.candidate.status == "COMPLETED":
            logger.warning("Task update blocked on COMPLETED candidate | task_id=%s candidate_id=%s", task_id, db_task.candidate_id)
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot modify tasks after candidate is marked COMPLETED",
            )

        # Exact 3 fields update (is_done, for audit trails updated_by_id, completed_at).
        db_task.is_done = updated_task.is_done
        db_task.updated_by_id = current_user.id

        if updated_task.is_done:
            db_task.completed_at = datetime.now(timezone.utc)
        else:
            db_task.completed_at = None  # Untick kela tar juna timestamp reset karto.

        db.commit()
        db.refresh(db_task)
        logger.info("Task updated | task_id=%s is_done=%s by_user=%s", db_task.id, db_task.is_done, current_user.id)
        return db_task

    except SQLAlchemyError:
        db.rollback()
        logger.exception("DB error updating task | id=%s", task_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update task",
        )