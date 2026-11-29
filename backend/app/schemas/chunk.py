from pydantic import BaseModel, ConfigDict, computed_field


class ChunkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    handbook_source_id: int
    chunk_index: int
    text: str
    pdf_page_start: int
    pdf_page_end: int
    page_label_start: str | None
    page_label_end: str | None
    chapter: str | None
    section: str | None
    has_table: bool
    reliable: bool

    @computed_field
    @property
    def page_text(self) -> str:
        """Printed page(s), e.g. 'page 11' or 'pages 11-12'. Falls back to the PDF position."""
        start, end = self.page_label_start, self.page_label_end
        if start is None:
            return f"PDF page {self.pdf_page_start}"
        return f"page {start}" if start == end or end is None else f"pages {start}-{end}"

    @computed_field
    @property
    def citation(self) -> str:
        parts = [p for p in (self.chapter, self.section, self.page_text) if p]
        return ", ".join(parts)

    @computed_field
    @property
    def warning(self) -> str | None:
        if not self.reliable:
            return ("This page is printed sideways and could not be read reliably. "
                    "Check the page in the handbook itself.")
        if self.has_table:
            return ("This passage may include a table. Table cells can be misaligned in extracted text, "
                    "so check any numbers on the page in the handbook.")
        return None