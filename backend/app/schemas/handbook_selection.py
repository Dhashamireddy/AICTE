from pydantic import BaseModel, Field


class HandbookSelection(BaseModel):
    handbook_source_id: int = Field(gt=0)