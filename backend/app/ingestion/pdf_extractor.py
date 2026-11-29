"""Step 1 of the handbook pipeline: read a PDF into clean paragraphs, page by page.

For every page this works out:
- the PRINTED page number (e.g. "iv", "13"), which differs from the PDF page position
- the paragraphs of real content (running headers and page numbers removed)
- whether the page has a table, and whether its text can be trusted
"""
import re
from collections import Counter
from dataclasses import dataclass, field

import pymupdf

LABEL_PATTERN = re.compile(r"^(\d{1,3}|[ivxlc]{1,6})$", re.IGNORECASE)
EDGE_FRACTION = 0.12        # top/bottom 12% of a page is margin: headers and page numbers live here
ROTATED_THRESHOLD = 0.3     # if over 30% of the characters are sideways, the page is unreliable


@dataclass
class PageText:
    pdf_page: int                       # 1-based position in the PDF file
    label: str | None                   # number printed on the page, e.g. "iv" or "13"
    paragraphs: list[str] = field(default_factory=list)
    has_table: bool = False
    reliable: bool = True


def _clean(text: str) -> str:
    """Collapses line breaks, tabs and repeated spaces into single spaces."""
    return " ".join(text.replace("\u00ad", "").split())


def _rotated_ratio(page: pymupdf.Page) -> float:
    """Share of characters that are not written left-to-right (sideways text)."""
    total = sideways = 0
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            count = sum(len(span["text"]) for span in line["spans"])
            total += count
            if abs(line["dir"][0]) < 0.9:
                sideways += count
    return sideways / total if total else 0.0


def _has_table(page: pymupdf.Page) -> bool:
    try:
        for table in page.find_tables().tables:
            rows = table.extract()
            if len(rows) >= 3 and len(rows[0]) >= 3:
                return True
    except Exception:
        pass  # table detection is a best-effort hint, never a reason to fail
    return False


def _fill_missing_labels(pages: list[PageText]) -> None:
    """Pages whose number could not be read get one worked out from the numbered pages around them.

    Example: if PDF page 17 is printed "1", the offset is 16, so an unreadable PDF page 22 is "6".
    Only pages between the first and last numbered body pages are filled in.
    """
    numbered = [(p.pdf_page, int(p.label)) for p in pages if p.label and p.label.isdigit()]
    if not numbered:
        return
    offset = Counter(pdf - label for pdf, label in numbered).most_common(1)[0][0]
    first = min(pdf for pdf, _ in numbered)
    last = max(pdf for pdf, _ in numbered)
    for page in pages:
        if page.label is None and first <= page.pdf_page <= last:
            page.label = str(page.pdf_page - offset)


def extract_pages(pdf_path: str, detect_tables: bool = True) -> list[PageText]:
    doc = pymupdf.open(pdf_path)
    raw = []  # (page, [(text, zone)], label)

    for index, page in enumerate(doc, start=1):
        height = page.rect.height
        label = None
        blocks = []
        for block in page.get_text("blocks", sort=True):
            if block[6] != 0:  # 0 = text block; skip images
                continue
            text = _clean(block[4])
            if not text:
                continue
            if block[1] < EDGE_FRACTION * height:
                zone = "top"
            elif block[1] > (1 - EDGE_FRACTION) * height:
                zone = "bottom"
            else:
                zone = "body"
            if zone != "body" and LABEL_PATTERN.match(text):
                if label is None or zone == "bottom":
                    label = text
                continue  # the page number itself is not content
            blocks.append((text, zone))
        raw.append((page, blocks, label))

    # Text that repeats in the margins of many pages is a running header/footer, not content.
    margin_counts = Counter(text for _, blocks, _ in raw for text, zone in blocks if zone != "body")
    threshold = max(3, 0.2 * len(raw))
    running = {text for text, count in margin_counts.items() if count >= threshold}

    pages: list[PageText] = []
    for index, (page, blocks, label) in enumerate(raw, start=1):
        pages.append(
            PageText(
                pdf_page=index,
                label=label,
                paragraphs=[text for text, _ in blocks if text not in running],
                has_table=_has_table(page) if detect_tables else False,
                reliable=_rotated_ratio(page) <= ROTATED_THRESHOLD,
            )
        )
    _fill_missing_labels(pages)
    return pages