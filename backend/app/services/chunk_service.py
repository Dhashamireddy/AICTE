from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import HandbookChunk, HandbookSource
from app.services.exceptions import NotFoundError


def search_chunks(
    db: Session, handbook_source_id: int, q: str | None = None, page: str | None = None, limit: int = 20
) -> list[HandbookChunk]:
    """Simple keyword search: every word in q must appear in the chunk (any case)."""
    if db.get(HandbookSource, handbook_source_id) is None:
        raise NotFoundError("Handbook edition")

    stmt = select(HandbookChunk).where(HandbookChunk.handbook_source_id == handbook_source_id)
    for word in (q or "").split():
        stmt = stmt.where(HandbookChunk.text.icontains(word, autoescape=True))
    if page:
        stmt = stmt.where(or_(HandbookChunk.page_label_start == page, HandbookChunk.page_label_end == page))
    return list(db.scalars(stmt.order_by(HandbookChunk.chunk_index).limit(limit)))