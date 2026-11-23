from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import ChecklistStatus
from app.schemas.requirement import RequirementRead


class ChecklistItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    application_id: int
    status: ChecklistStatus
    notes: str | None
    item_type: str | None
    requirement: RequirementRead
    updated_at: datetime


class ChecklistSummary(BaseModel):
    total: int
    pending: int
    in_progress: int
    done: int
    percent_complete: float


class ChecklistRead(BaseModel):
    items: list[ChecklistItemRead]
    summary: ChecklistSummary


class ChecklistItemUpdate(BaseModel):
    status: ChecklistStatus | None = None
    notes: str | None = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def at_least_one_field(self):
        if self.status is None and self.notes is None:
            raise ValueError("Provide status and/or notes")
        return self
        