"""Step 2 of the handbook pipeline: cut the paragraphs into chunks that keep their context.

Each chunk remembers which chapter and section it belongs to and which pages it spans,
so every answer the AI gives later can point to a real place in the handbook.
"""
import re
from dataclasses import dataclass

from app.ingestion.pdf_extractor import PageText

# Top-level headings in the AICTE handbook: CHAPTER-II, ANNEXURE-3, AFFIDAVIT-5, FORMAT-1, CERTIFICATE-2
TOP_HEADING = re.compile(r"^(CHAPTER|ANNEXURE|AFFIDAVIT|FORMAT|CERTIFICATE)\s*-\s*([IVX]+|\d+)\b")
# Numbered section headings such as "2.1 Introduction" (no dot after the number).
# Clauses like "2.1.3 ..." and list items like "2.5. Civil Engineering" are NOT headings.
SECTION_HEADING = re.compile(r"^(\d{1,2}\.\d{1,2})\s+([A-Z][^.:]{2,100})$")

MAX_CHARS = 1500
MIN_CHARS = 25


@dataclass
class Chunk:
    text: str
    pdf_page_start: int
    pdf_page_end: int
    page_label_start: str | None
    page_label_end: str | None
    chapter: str | None
    section: str | None
    has_table: bool
    reliable: bool


def _split_long(text: str, max_chars: int) -> list[str]:
    """Splits one very long paragraph at sentence ends (or spaces) so no piece exceeds max_chars."""
    pieces = []
    while len(text) > max_chars:
        cut = text.rfind(". ", 0, max_chars)
        cut = cut + 1 if cut > max_chars // 3 else text.rfind(" ", 0, max_chars)
        if cut <= 0:
            cut = max_chars
        pieces.append(text[:cut].strip())
        text = text[cut:].strip()
    if text:
        pieces.append(text)
    return pieces


def build_chunks(pages: list[PageText], max_chars: int = MAX_CHARS, min_chars: int = MIN_CHARS) -> list[Chunk]:
    chunks: list[Chunk] = []
    chapter: str | None = None
    section: str | None = None
    current: list[tuple[str, PageText]] = []
    start_chapter = start_section = None

    def flush() -> None:
        nonlocal current
        if not current:
            return
        text = "\n".join(paragraph for paragraph, _ in current)
        pages_used = [page for _, page in current]
        if len(text) >= min_chars:
            chunks.append(
                Chunk(
                    text=text,
                    pdf_page_start=pages_used[0].pdf_page,
                    pdf_page_end=pages_used[-1].pdf_page,
                    page_label_start=pages_used[0].label,
                    page_label_end=pages_used[-1].label,
                    chapter=start_chapter,
                    section=start_section,
                    has_table=any(p.has_table for p in pages_used),
                    reliable=all(p.reliable for p in pages_used),
                )
            )
        current = []

    def add(text: str, page: PageText) -> None:
        nonlocal start_chapter, start_section
        size = sum(len(t) for t, _ in current)
        if current and size + len(text) > max_chars:
            flush()
        if not current:
            start_chapter, start_section = chapter, section
        current.append((text, page))

    for page in pages:
        for position, paragraph in enumerate(page.paragraphs):
            if position < 3 and len(paragraph) <= 200 and TOP_HEADING.match(paragraph):
                flush()
                chapter, section = paragraph[:200], None
            elif (chapter or "").startswith("CHAPTER") and len(paragraph) <= 110 and SECTION_HEADING.match(paragraph):
                # Only inside chapters: annexures contain numbered lists that merely look like headings.
                flush()
                section = paragraph[:200]
            for piece in _split_long(paragraph, max_chars):
                add(piece, page)
    flush()
    return chunks