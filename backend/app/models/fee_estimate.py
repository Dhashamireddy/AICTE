from datetime import datetime
from decimal import Decimal

from sqlalchemy import JSON, Boolean, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.user import utcnow


class FeeEstimate(Base):
    """A saved fee calculation. Every calculation creates a new row, so history is kept."""

    __tablename__ = "fee_estimates"

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id", ondelete="CASCADE"), index=True)
    handbook_source_id: Mapped[int] = mapped_column(ForeignKey("handbook_sources.id"))
    total_paise: Mapped[int] = mapped_column(Integer)
    breakdown: Mapped[list] = mapped_column(JSON)      # one entry per fee line
    assumptions: Mapped[list] = mapped_column(JSON)    # plain-English notes shown to the user
    has_unverified_fees: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)

    application = relationship("Application")

    @property
    def total_inr(self) -> float:
        return float(Decimal(self.total_paise) / 100)