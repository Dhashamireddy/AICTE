import pytest

from app.services.exceptions import NotFoundError
from app.services.verification_service import get_items, mark_verified
from tests.helpers import make_fee_rule, make_handbook, make_requirement, run_with_db


def test_marks_a_fee_rule_verified_with_todays_date(client):
    hb = make_handbook(client)
    make_fee_rule(client, hb["id"], section_ref="TEST Section 1", page_number=3)
    run_with_db(client, lambda db: mark_verified(db, "fee-rules", [1]))
    rule = client.get("/api/fee-rules").json()[0]
    assert rule["verified"] is True and rule["verified_on"] is not None


def test_marks_requirements_too(client):
    hb = make_handbook(client)
    make_requirement(client, hb["id"], section_ref="TEST Section 2", page_number=9)
    run_with_db(client, lambda db: mark_verified(db, "requirements", [1]))
    assert client.get("/api/requirements").json()[0]["verified"] is True


def test_cannot_verify_an_entry_without_a_handbook_reference(client):
    from app.services.exceptions import ConflictError

    hb = make_handbook(client)
    make_fee_rule(client, hb["id"])  # no section or page
    with pytest.raises(ConflictError):
        run_with_db(client, lambda db: mark_verified(db, "fee-rules", [1]))
    assert client.get("/api/fee-rules").json()[0]["verified"] is False


def test_unknown_id_is_reported_and_nothing_changes(client):
    hb = make_handbook(client)
    make_fee_rule(client, hb["id"], section_ref="TEST Section 1", page_number=3)
    with pytest.raises(NotFoundError):
        run_with_db(client, lambda db: mark_verified(db, "fee-rules", [1, 99]))
    assert client.get("/api/fee-rules").json()[0]["verified"] is False


def test_unknown_kind_is_rejected(client):
    with pytest.raises(ValueError):
        run_with_db(client, lambda db: get_items(db, "spaceships", [1]))


def test_there_is_no_web_endpoint_to_mark_things_verified(client):
    from app.main import app

    paths = " ".join(route.path for route in app.routes)
    assert "verify" not in paths