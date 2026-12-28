from datetime import datetime
from pydantic import BaseModel, ConfigDict
from typing import Optional

class OnboardingTaskPatch(BaseModel):
    is_done: bool


class OnboardingTaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    candidate_id: int
    title: str
    is_done: bool
    updated_by_id: int | None
    completed_at: datetime | None