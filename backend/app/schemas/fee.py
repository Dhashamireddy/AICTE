from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator

from app.models.enums import FeeCalculationType
from app.schemas.requirement import ApplicabilityConditions


class FeeRuleCreate(BaseModel):
    handbook_source_id: int = Field(gt=0)
    name: str = Field(min_length=3, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    calculation_type: FeeCalculationType
    # Rupees with at most 2 decimal places, e.g. 1500.50
    amount_inr: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    applicability: ApplicabilityConditions = Field(default_factory=ApplicabilityConditions)
    section_ref: str | None = Field(default=None, max_length=120)
    page_number: int | None = Field(default=None, ge=1, le=5000)
    verified: bool = False
    verified_on: date | None = None

    @model_validator(mode="after")
    def verified_needs_source(self):
        if self.verified and not (self.section_ref and self.page_number and self.verified_on):
            raise ValueError("A verified fee rule needs section_ref, page_number and verified_on")
        return self


class FeeRuleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    handbook_source_id: int
    name: str
    description: str | None
    calculation_type: FeeCalculationType
    amount_inr: float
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


class FeeLine(BaseModel):
    rule_id: int
    name: str
    calculation_type: FeeCalculationType
    unit_amount_inr: float
    quantity: int
    line_total_inr: float
    verified: bool
    section_ref: str | None
    page_number: int | None


class FeeEstimateRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    application_id: int
    handbook_source_id: int
    total_inr: float
    breakdown: list[FeeLine]
    assumptions: list[str]
    has_unverified_fees: bool
    created_at: datetime