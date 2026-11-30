import pytest

from app.ingestion.page_index import PageIndex
from tests.pdf_fixtures import make_test_pdf


@pytest.fixture()
def index(tmp_path):
    return PageIndex(make_test_pdf(str(tmp_path / "test.pdf")))


def test_knows_which_printed_pages_exist(index):
    assert index.has_page("1") and index.has_page("i")
    assert not index.has_page("99")


def test_maps_printed_page_to_pdf_page(index):
    assert index.pdf_page("1") == 3


def test_finds_text_on_the_right_page_ignoring_spacing_and_case(index):
    assert index.contains("1", "shall provide CLASSROOMS  as described")


def test_does_not_find_text_that_is_not_on_that_page(index):
    assert not index.contains("1", "spaceship")
    assert not index.contains("2", "classrooms")   # that sentence is on printed page 1 only


def test_a_missing_page_contains_nothing(index):
    assert not index.contains("99", "classrooms")


def test_normal_pages_need_the_phrase_in_order(index):
    assert not index.contains("1", "described as classrooms")


def test_sideways_pages_accept_the_words_in_any_order(index):
    assert not index.is_reliable("3")
    assert index.contains("3", "0.50 0.05")   # scrambled order is tolerated only on sideways pages