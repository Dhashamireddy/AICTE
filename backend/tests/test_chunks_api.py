import pytest

from app.database import get_db
from app.ingestion.pipeline import ingest_handbook
from app.main import app
from tests.helpers import make_handbook
from tests.pdf_fixtures import make_test_pdf


def ingest(client, pdf_path, handbook_id):
    """Runs the ingestion against the same in-memory database the test client uses."""
    generator = app.dependency_overrides[get_db]()
    db = next(generator)
    try:
        return ingest_handbook(db, pdf_path, handbook_id, detect_tables=False)
    finally:
        generator.close()


@pytest.fixture()
def loaded(client, tmp_path):
    handbook = make_handbook(client)
    stats = ingest(client, make_test_pdf(str(tmp_path / "test.pdf")), handbook["id"])
    return handbook, stats


def search(client, handbook_id, **params):
    return client.get(f"/api/handbooks/{handbook_id}/chunks", params=params)


def test_ingestion_reports_what_it_found(loaded):
    _, stats = loaded
    assert stats["pdf_pages"] == 7
    assert stats["pages_with_label"] == 6
    assert stats["unreliable_pages"] == [5]
    assert stats["chunks"] > 0


def test_search_returns_citation_with_chapter_section_and_printed_page(client, loaded):
    handbook, _ = loaded
    result = search(client, handbook["id"], q="laboratories").json()
    assert len(result) == 1
    assert result[0]["citation"] == "CHAPTER-I Grant of Approval for New Institution, 1.1 Introduction, page 1"
    assert result[0]["warning"] is None


def test_search_needs_all_words(client, loaded):
    handbook, _ = loaded
    assert len(search(client, handbook["id"], q="classrooms laboratories").json()) == 1
    assert search(client, handbook["id"], q="classrooms spaceship").json() == []


def test_search_is_case_insensitive(client, loaded):
    handbook, _ = loaded
    assert len(search(client, handbook["id"], q="CLASSROOMS").json()) == 1


def test_percent_sign_is_not_a_wildcard(client, loaded):
    handbook, _ = loaded
    assert search(client, handbook["id"], q="%").json() == []


def test_filter_by_printed_page_including_inferred_number(client, loaded):
    handbook, _ = loaded
    result = search(client, handbook["id"], page="4").json()
    assert result and "Documents must be uploaded" in result[0]["text"]


def test_sideways_page_chunk_carries_a_warning(client, loaded):
    handbook, _ = loaded
    result = search(client, handbook["id"], page="3").json()
    assert result and result[0]["reliable"] is False
    assert "sideways" in result[0]["warning"]


def test_reingesting_replaces_chunks_instead_of_duplicating(client, loaded, tmp_path):
    handbook, first = loaded
    second = ingest(client, make_test_pdf(str(tmp_path / "again.pdf")), handbook["id"])
    assert second["chunks"] == first["chunks"]
    assert len(search(client, handbook["id"], limit=100).json()) == first["chunks"]


def test_unknown_handbook_is_404(client):
    assert search(client, 99, q="x").status_code == 404