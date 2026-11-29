"""Runs the whole ingestion: PDF -> clean paragraphs -> chunks -> database."""
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.ingestion.chunker import build_chunks
from app.ingestion.pdf_extractor import extract_pages
from app.models import HandbookChunk, HandbookSource
from app.services.exceptions import NotFoundError


def ingest_handbook(db: Session, pdf_path: str, handbook_source_id: int, detect_tables: bool = True) -> dict:
    """Reads a handbook PDF and stores its chunks. Running it again replaces the old chunks."""
    if db.get(HandbookSource, handbook_source_id) is None:
        raise NotFoundError("Handbook edition")

    pages = extract_pages(pdf_path, detect_tables=detect_tables)
    chunks = build_chunks(pages)

    try:
        db.execute(delete(HandbookChunk).where(HandbookChunk.handbook_source_id == handbook_source_id))
        db.add_all(
            HandbookChunk(
                handbook_source_id=handbook_source_id,
                chunk_index=index,
                text=chunk.text,
                pdf_page_start=chunk.pdf_page_start,
                pdf_page_end=chunk.pdf_page_end,
                page_label_start=chunk.page_label_start,
                page_label_end=chunk.page_label_end,
                chapter=chunk.chapter,
                section=chunk.section,
                has_table=chunk.has_table,
                reliable=chunk.reliable,
            )
            for index, chunk in enumerate(chunks)
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    return {
        "pdf_pages": len(pages),
        "pages_with_label": sum(1 for p in pages if p.label),
        "table_pages": [p.pdf_page for p in pages if p.has_table],
        "unreliable_pages": [p.pdf_page for p in pages if not p.reliable],
        "chunks": len(chunks),
        "chunks_with_table": sum(1 for c in chunks if c.has_table),
        "chunks_unreliable": sum(1 for c in chunks if not c.reliable),
    }