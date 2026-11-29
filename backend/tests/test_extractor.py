import pytest

from app.ingestion.pdf_extractor import extract_pages
from tests.pdf_fixtures import HEADER, make_test_pdf


@pytest.fixture()
def pages(tmp_path):
    return extract_pages(make_test_pdf(str(tmp_path / "test.pdf")), detect_tables=False)


def test_reads_every_page(pages):
    assert [p.pdf_page for p in pages] == [1, 2, 3, 4, 5, 6, 7]


def test_printed_page_labels_differ_from_pdf_position(pages):
    # cover has none, then roman "i", then arabic numbers starting at 1 on PDF page 3
    assert [p.label for p in pages] == [None, "i", "1", "2", "3", "4", "5"]


def test_missing_page_number_is_worked_out_from_neighbours(pages):
    assert pages[5].pdf_page == 6 and pages[5].label == "4"


def test_running_header_and_page_numbers_are_removed(pages):
    everything = " ".join(" ".join(p.paragraphs) for p in pages)
    assert HEADER not in everything
    assert "i" not in [para for p in pages for para in p.paragraphs]


def test_sideways_page_is_flagged_unreliable(pages):
    assert [p.reliable for p in pages] == [True, True, True, True, False, True, True]