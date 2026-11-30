"""Lets us ask: "does this exact text really appear on printed page N of the handbook?"

Used to check every entry we load (a fee, a document requirement) against the PDF itself,
so that nothing can be entered with a made-up page reference or a mistyped number.
"""
import re

from app.ingestion.pdf_extractor import PageText, extract_pages


def _squash(text: str) -> str:
    """Lowercase and keep only letters, digits and dots, so spacing and line breaks do not matter."""
    return re.sub(r"[^a-z0-9.]+", "", text.lower())


def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9.]+", text.lower()))


class PageIndex:
    def __init__(self, pdf_path: str):
        self._pages: dict[str, PageText] = {
            page.label: page for page in extract_pages(pdf_path, detect_tables=False) if page.label
        }

    def has_page(self, label: str) -> bool:
        return label in self._pages

    def pdf_page(self, label: str) -> int | None:
        page = self._pages.get(label)
        return page.pdf_page if page else None

    def is_reliable(self, label: str) -> bool:
        page = self._pages.get(label)
        return bool(page and page.reliable)

    def contains(self, label: str, phrase: str) -> bool:
        """True if the phrase appears on the printed page.

        On a sideways page the extracted text is scrambled, so there we accept the phrase if
        all of its words are on the page. That is weaker, which is why a person still has to
        look at the page image before anything is marked verified.
        """
        page = self._pages.get(label)
        if page is None:
            return False
        text = " ".join(page.paragraphs)
        if _squash(phrase) in _squash(text):
            return True
        if not page.reliable:
            wanted = _words(phrase)
            return bool(wanted) and wanted <= _words(text)
        return False