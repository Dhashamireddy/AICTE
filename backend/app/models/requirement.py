from datetime import date, datetime

from sqlalchemy import JSON, Boolean, CheckConstraint, Date, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import RequirementCategory, values
from app.models.user import utcnow


class Requirement(Base):
    """One requirement taken from ONE handbook edition.

    Rule: a requirement may only be marked verified if it has a section, a page number
    and a verification date. The database itself enforces this (see CheckConstraint).
    """

    __tablename__ = "requirements"
    __table_args__ = (
        CheckConstraint(f"category IN ({values(RequirementCategory)})", name="ck_requirement_category"),
        CheckConstraint(
            "verified = 0 OR (section_ref IS NOT NULL AND page_number IS NOT NULL AND verified_on IS NOT NULL)",
            name="ck_requirement_verified_needs_source",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    handbook_source_id: Mapped[int] = mapped_column(ForeignKey("handbook_sources.id", ondelete="CASCADE"), index=True)
    category: Mapped[str] = mapped_column(String(40), index=True)
    title: Mapped[str] = mapped_column(String(250))
    explanation: Mapped[str] = mapped_column(Text)
    # Conditions as lists. Empty/missing list means "applies to all".
    # Example: {"institution_types": [], "course_levels": ["diploma"], "categories": []}
    applicability: Mapped[dict | None] = mapped_column(JSON)
    section_ref: Mapped[str | None] = mapped_column(String(120))
    page_number: Mapped[int | None] = mapped_column(Integer)
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    verified_on: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)

    handbook_source = relationship("HandbookSource")