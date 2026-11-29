from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.user import utcnow


class HandbookChunk(Base):
    """One searchable piece of a handbook, with exactly where it came from.

    Page numbers are stored twice on purpose:
    - pdf_page_*  : position in the PDF file (1 = first page of the file)
    - page_label_*: the number PRINTED on the page (e.g. "iv" or "13"). Citations use this one,
                    because it is what a person sees when they open the handbook.
    """

    __tablename__ = "handbook_chunks"
    __table_args__ = (
        UniqueConstraint("handbook_source_id", "chunk_index", name="uq_chunk_handbook_index"),
        CheckConstraint("pdf_page_start <= pdf_page_end", name="ck_chunk_page_order"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    handbook_source_id: Mapped[int] = mapped_column(ForeignKey("handbook_sources.id", ondelete="CASCADE"), index=True)
    chunk_index: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)
    pdf_page_start: Mapped[int] = mapped_column(Integer)
    pdf_page_end: Mapped[int] = mapped_column(Integer)
    page_label_start: Mapped[str | None] = mapped_column(String(10))
    page_label_end: Mapped[str | None] = mapped_column(String(10))
    chapter: Mapped[str | None] = mapped_column(String(200))
    section: Mapped[str | None] = mapped_column(String(200))
    has_table: Mapped[bool] = mapped_column(Boolean, default=False)   # page contains a table: cells may be misaligned
    reliable: Mapped[bool] = mapped_column(Boolean, default=True)     # False for sideways pages that read as scrambled text
    created_at: Mapped[datetime] = mapped_column(default=utcnow)