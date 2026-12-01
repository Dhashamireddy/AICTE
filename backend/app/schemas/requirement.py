from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator

from app.models.enums import (
    ApplicationCategory, CourseLevel, InstitutionAttribute, InstitutionType, ProgrammeGroup, RequirementCategory,
)


class ApplicabilityConditions(BaseModel):
    """When something applies. Anything left empty means "no restriction".

    institution_types / course_levels / categories / programme_groups: the application's value must be in the list.
    existing_approval: True = only institutions WITH AICTE approval, False = only WITHOUT.
    any_of_attributes: the institution must have AT LEAST ONE of these attributes.
    none_of_attributes: the institution must have NONE of these attributes.
    """

    institution_types: list[InstitutionType] = Field(default_factory=list)
    course_levels: list[CourseLevel] = Field(default_factory=list)
    categories: list[ApplicationCategory] = Field(default_factory=list)
    programme_groups: list[ProgrammeGroup] = Field(default_factory=list)
    existing_approval: bool | None = None
    any_of_attributes: list[InstitutionAttribute] = Field(default_factory=list)
    none_of_attributes: list[InstitutionAttribute] = Field(default_factory=list)


class RequirementCreate(BaseModel):
    handbook_source_id: int = Field(gt=0)
    category: RequirementCategory
    title: str = Field(min_length=3, max_length=250)
    explanation: str = Field(min_length=3, max_length=4000)
    applicability: ApplicabilityConditions = Field(default_factory=ApplicabilityConditions)
    section_ref: str | None = Field(default=None, max_length=120)
    page_number: int | None = Field(default=None, ge=1, le=5000)
    verified: bool = False
    verified_on: date | None = None

    @model_validator(mode="after")
    def verified_needs_source(self):
        if self.verified and not (self.section_ref and self.page_number and self.verified_on):
            raise ValueError("A verified requirement needs section_ref, page_number and verified_on")
        return self


class RequirementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    handbook_source_id: int
    category: RequirementCategory
    title: str
    explanation: str
    applicability: ApplicabilityConditions | None
    section_ref: str | None
    page_number: int | None
    verified: bool
    verified_on: date | None
    created_at: datetime

    @computed_field
    @property
    def verification_status(self) -> str:
        return "verified" if self.verified else "unverified"