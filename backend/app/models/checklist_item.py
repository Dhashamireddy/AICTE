from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import ChecklistStatus, checklist_type, values
from app.models.user import utcnow


class ChecklistItem(Base):
    """Links one application to one applicable requirement and tracks progress on it."""

    __tablename__ = "checklist_items"
    __table_args__ = (
        UniqueConstraint("application_id", "requirement_id", name="uq_checklist_application_requirement"),
        CheckConstraint(f"status IN ({values(ChecklistStatus)})", name="ck_checklist_status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id", ondelete="CASCADE"), index=True)
    requirement_id: Mapped[int] = mapped_column(ForeignKey("requirements.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(20), default=ChecklistStatus.PENDING.value)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(default=utcnow, onupdate=utcnow)

    requirement = relationship("Requirement")

    @property
    def item_type(self) -> str | None:
        return checklist_type(self.requirement.category)