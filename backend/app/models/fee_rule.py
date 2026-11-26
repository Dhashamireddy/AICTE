from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import JSON, Boolean, CheckConstraint, Date, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import FeeCalculationType, values
from app.models.user import utcnow


class FeeRule(Base):
    """One fee rule from ONE handbook edition.

    Money is stored as whole paise (integer) to avoid floating-point rounding errors.
    Like requirements, a rule can only be 'verified' if it has a section, page and date.
    """

    __tablename__ = "fee_rules"
    __table_args__ = (
        CheckConstraint(f"calculation_type IN ({values(FeeCalculationType)})", name="ck_fee_rule_type"),
        CheckConstraint("amount_paise >= 0", name="ck_fee_rule_amount_nonnegative"),
        CheckConstraint(
            "verified = 0 OR (section_ref IS NOT NULL AND page_number IS NOT NULL AND verified_on IS NOT NULL)",
            name="ck_fee_rule_verified_needs_source",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    handbook_source_id: Mapped[int] = mapped_column(ForeignKey("handbook_sources.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)
    calculation_type: Mapped[str] = mapped_column(String(30))
    amount_paise: Mapped[int] = mapped_column(Integer)
    applicability: Mapped[dict | None] = mapped_column(JSON)
    section_ref: Mapped[str | None] = mapped_column(String(120))
    page_number: Mapped[int | None] = mapped_column(Integer)
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    verified_on: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)

    handbook_source = relationship("HandbookSource")

    @property
    def amount_inr(self) -> float:
        return float(Decimal(self.amount_paise) / 100)