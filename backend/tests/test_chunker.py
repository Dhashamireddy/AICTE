from app.ingestion.chunker import _split_long, build_chunks
from app.ingestion.pdf_extractor import PageText


def page(number, label, *paragraphs, reliable=True, has_table=False):
    return PageText(pdf_page=number, label=label, paragraphs=list(paragraphs), reliable=reliable, has_table=has_table)


SAMPLE = [
    page(1, "1", "CHAPTER-I Grant of Approval for New Institution", "1.1 Introduction",
         "The institution shall provide classrooms as described."),
    page(2, "2", "1.2 Timeline", "Applications are invited through a public notice.", reliable=False),
    page(3, "3", "ANNEXURE-1 Documents to be uploaded", "List of documents to submit."),
]


def test_chunks_know_their_chapter_and_section():
    chunks = build_chunks(SAMPLE)
    intro = next(c for c in chunks if "classrooms" in c.text)
    assert intro.chapter == "CHAPTER-I Grant of Approval for New Institution"
    assert intro.section == "1.1 Introduction"
    timeline = next(c for c in chunks if "public notice" in c.text)
    assert timeline.section == "1.2 Timeline"


def test_new_chapter_resets_the_section():
    annex = next(c for c in build_chunks(SAMPLE) if "List of documents" in c.text)
    assert annex.chapter.startswith("ANNEXURE-1")
    assert annex.section is None


def test_chunks_keep_printed_page_numbers():
    timeline = next(c for c in build_chunks(SAMPLE) if "public notice" in c.text)
    assert (timeline.pdf_page_start, timeline.page_label_start) == (2, "2")


def test_unreliable_page_makes_chunk_unreliable():
    chunks = build_chunks(SAMPLE)
    assert next(c for c in chunks if "public notice" in c.text).reliable is False
    assert next(c for c in chunks if "classrooms" in c.text).reliable is True


def test_table_flag_is_carried_to_chunk():
    chunks = build_chunks([page(1, "1", "Some table row text that is long enough.", has_table=True)])
    assert chunks[0].has_table is True


def test_chunk_can_span_pages_and_records_both():
    chunks = build_chunks([page(1, "7", "First paragraph is here."), page(2, "8", "Second paragraph is here.")])
    assert len(chunks) == 1
    assert (chunks[0].page_label_start, chunks[0].page_label_end) == ("7", "8")


def test_long_paragraph_is_split_under_the_limit():
    text = ". ".join(f"Sentence number {i} is here" for i in range(40)) + "."
    pieces = _split_long(text, 200)
    assert len(pieces) > 1 and all(len(p) <= 200 for p in pieces)
    assert " ".join(pieces).replace("  ", " ") == text


def test_section_clause_with_three_numbers_is_not_a_heading():
    chunks = build_chunks([page(1, "1", "1.3.1 To grant approval for establishment of an institution is mandatory")])
    assert chunks[0].section is None


def test_tiny_fragments_are_dropped():
    assert build_chunks([page(1, "1", "ab")]) == []


def test_numbered_list_items_in_an_annexure_are_not_section_headings():
    """Regression: Annexure-13 lists courses as '2.5. Information Science and Engineering'.
    These were wrongly treated as headings and shredded into tiny chunks."""
    pages = [page(1, "1", "ANNEXURE-13 Major Disciplines and Courses",
                  "2.5. Information Science and Engineering", "2.6. Civil Environmental Engineering",
                  "2.7. Information Security Management")]
    chunks = build_chunks(pages)
    assert len(chunks) == 1
    assert chunks[0].section is None


def test_section_headings_are_only_recognised_inside_chapters():
    pages = [page(1, "1", "ANNEXURE-3 Norms for Land", "3.1 Land requirement for institutions")]
    assert all(c.section is None for c in build_chunks(pages))


def test_dotted_number_is_not_a_heading_even_inside_a_chapter():
    pages = [page(1, "1", "CHAPTER-II Extension", "2.5. Some list item that looks like a heading")]
    assert all(c.section is None for c in build_chunks(pages))