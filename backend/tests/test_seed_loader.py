import json
from decimal import Decimal
from pathlib import Path

import pytest

from app.ingestion.page_index import PageIndex
from app.schemas.requirement import ApplicabilityConditions
from app.services.exceptions import NotFoundError
from app.services.seed_loader import DataError, lakh_to_rupees, load_fee_rules
from tests.helpers import make_application, make_handbook, run_with_db
from tests.pdf_fixtures import make_test_pdf

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "handbook_data" / "fees_2024_27.json"
REAL = json.loads(DATA_FILE.read_text(encoding="utf-8"))
EDITION = REAL["handbook_edition"]


def fake_entry(**overrides):
    entry = {"name": "TEST ONLY fee", "calculation_type": "fixed", "amount_lakh": "0.15",
             "section_ref": "TEST Section 1", "page_number": 1, "evidence": ["classrooms as described"]}
    entry.update(overrides)
    return entry


@pytest.fixture()
def index(tmp_path):
    return PageIndex(make_test_pdf(str(tmp_path / "test.pdf")))


# ---------- money ----------

def test_lakh_is_converted_exactly():
    assert lakh_to_rupees("0.15") == Decimal("15000.00")
    assert lakh_to_rupees("1.25") == Decimal("125000.00")
    assert lakh_to_rupees("10.00") == Decimal("1000000.00")
    assert lakh_to_rupees("3.50") == Decimal("350000.00")


# ---------- loading rules ----------

def test_everything_loads_unverified(client):
    make_handbook(client, "TEST ONLY Edition")
    run_with_db(client, lambda db: load_fee_rules(db, "TEST ONLY Edition", [fake_entry()]))
    rule = client.get("/api/fee-rules").json()[0]
    assert rule["verified"] is False and rule["amount_inr"] == 15000.0


def test_unknown_edition_is_an_error(client):
    with pytest.raises(NotFoundError):
        run_with_db(client, lambda db: load_fee_rules(db, "No such edition", [fake_entry()]))


def test_loading_twice_changes_nothing(client):
    make_handbook(client, "TEST ONLY Edition")
    first = run_with_db(client, lambda db: load_fee_rules(db, "TEST ONLY Edition", [fake_entry()]))
    second = run_with_db(client, lambda db: load_fee_rules(db, "TEST ONLY Edition", [fake_entry()]))
    assert first == {"created": 1, "updated": 0, "unchanged": 0}
    assert second == {"created": 0, "updated": 0, "unchanged": 1}


def test_changed_entry_is_updated_and_loses_verification(client):
    from app.services.verification_service import mark_verified

    make_handbook(client, "TEST ONLY Edition")
    run_with_db(client, lambda db: load_fee_rules(db, "TEST ONLY Edition", [fake_entry()]))
    run_with_db(client, lambda db: mark_verified(db, "fee-rules", [1]))
    assert client.get("/api/fee-rules").json()[0]["verified"] is True

    result = run_with_db(client, lambda db: load_fee_rules(db, "TEST ONLY Edition", [fake_entry(amount_lakh="0.20")]))
    rule = client.get("/api/fee-rules").json()[0]
    assert result["updated"] == 1
    assert rule["amount_inr"] == 20000.0
    assert rule["verified"] is False and rule["verified_on"] is None


# ---------- evidence checks ----------

def test_entry_backed_by_the_pdf_is_accepted(client, index):
    make_handbook(client, "TEST ONLY Edition")
    result = run_with_db(client, lambda db: load_fee_rules(db, "TEST ONLY Edition", [fake_entry()], index))
    assert result["created"] == 1


def test_invented_text_is_rejected_and_nothing_is_saved(client, index):
    make_handbook(client, "TEST ONLY Edition")
    entries = [fake_entry(name="TEST ONLY good"), fake_entry(name="TEST ONLY bad", evidence=["spaceship tax"])]
    with pytest.raises(DataError) as error:
        run_with_db(client, lambda db: load_fee_rules(db, "TEST ONLY Edition", entries, index))
    assert "TEST ONLY bad" in str(error.value) and "spaceship tax" in str(error.value)
    assert client.get("/api/fee-rules").json() == []


def test_wrong_page_is_rejected(client, index):
    make_handbook(client, "TEST ONLY Edition")
    with pytest.raises(DataError):
        run_with_db(client, lambda db: load_fee_rules(db, "TEST ONLY Edition", [fake_entry(page_number=2)], index))


def test_nonexistent_page_is_rejected(client, index):
    make_handbook(client, "TEST ONLY Edition")
    with pytest.raises(DataError) as error:
        run_with_db(client, lambda db: load_fee_rules(db, "TEST ONLY Edition", [fake_entry(page_number=500)], index))
    assert "does not exist" in str(error.value)


def test_entry_without_evidence_is_rejected(client, index):
    make_handbook(client, "TEST ONLY Edition")
    with pytest.raises(DataError):
        run_with_db(client, lambda db: load_fee_rules(db, "TEST ONLY Edition", [fake_entry(evidence=[])], index))


def test_entry_without_a_page_reference_is_rejected(client):
    make_handbook(client, "TEST ONLY Edition")
    with pytest.raises(DataError):
        run_with_db(client, lambda db: load_fee_rules(db, "TEST ONLY Edition", [fake_entry(page_number=None)]))


def test_duplicate_names_in_the_file_are_rejected(client):
    make_handbook(client, "TEST ONLY Edition")
    with pytest.raises(DataError):
        run_with_db(client, lambda db: load_fee_rules(db, "TEST ONLY Edition", [fake_entry(), fake_entry()]))


# ---------- the real data file ----------

def test_real_data_file_is_well_formed():
    rules = REAL["fee_rules"]
    assert len(rules) == 6
    assert len({r["name"] for r in rules}) == len(rules)
    for rule in rules:
        assert rule["section_ref"] and rule["page_number"] >= 1 and rule["evidence"]
        assert rule["where_to_look"] and rule["interpretation_note"]
        assert "verified" not in rule, "data files must never pre-verify entries"
        assert Decimal(rule["amount_lakh"]).as_tuple().exponent >= -2
        ApplicabilityConditions(**rule["applicability"])  # valid condition names only


def load_real_fees(client):
    make_handbook(client, EDITION)
    run_with_db(client, lambda db: load_fee_rules(db, EDITION, REAL["fee_rules"]))
    return client.get("/api/handbooks").json()[0]["id"]


def total(client, handbook_id, **kwargs):
    app = make_application(client, handbook_id, **kwargs)
    return client.post(f"/api/applications/{app['id']}/fees/estimate").json()["total_inr"]


@pytest.mark.parametrize("kwargs, expected", [
    # NEW institutions: Table 1.1
    (dict(institution_type="government", has_existing_aicte_approval=False), 100000.0),
    (dict(institution_type="private_self_financing", has_existing_aicte_approval=False), 1000000.0),
    (dict(institution_type="private_self_financing", has_existing_aicte_approval=False, exclusively_for_women=True), 100000.0),
    (dict(institution_type="private_self_financing", has_existing_aicte_approval=False, in_special_region=True), 100000.0),
    (dict(institution_type="private_self_financing", has_existing_aicte_approval=False, exclusively_for_pwbd=True), 100000.0),
    (dict(institution_type="government_aided", has_existing_aicte_approval=False), 1000000.0),
    # EXISTING institutions adding a new course: Table 2.1, first column
    (dict(institution_type="government", has_existing_aicte_approval=True, category="new_course"), 25000.0),
    (dict(institution_type="central_or_state_university", has_existing_aicte_approval=True, category="new_course"), 25000.0),
    (dict(institution_type="private_self_financing", has_existing_aicte_approval=True, category="new_course"), 350000.0),
    (dict(institution_type="government_aided", has_existing_aicte_approval=True, category="new_course"), 350000.0),
    # EXISTING institutions increasing intake: Table 2.1, second column
    (dict(institution_type="government", has_existing_aicte_approval=True, category="increase_intake"), 15000.0),
    (dict(institution_type="private_self_financing", has_existing_aicte_approval=True, category="increase_intake"), 125000.0),
])
def test_real_fees_for_each_kind_of_institution(client, kwargs, expected):
    assert total(client, load_real_fees(client), **kwargs) == expected


def test_exactly_one_real_fee_applies_to_every_kind_of_institution(client):
    """Never two fees, never none, whatever the institution says about itself."""
    handbook_id = load_real_fees(client)
    types = ["government", "government_aided", "private_self_financing", "central_or_state_university", "other"]
    for existing in (False, True):
        for institution_type in types:
            for category in ("new_course", "increase_intake"):
                for flags in ([{}] if existing else [
                        {"in_special_region": a, "exclusively_for_women": b, "exclusively_for_pwbd": c}
                        for a in (False, True) for b in (False, True) for c in (False, True)]):
                    app = make_application(client, handbook_id, institution_type=institution_type, category=category,
                                           has_existing_aicte_approval=existing, **flags)
                    lines = client.post(f"/api/applications/{app['id']}/fees/estimate").json()["breakdown"]
                    assert len(lines) == 1, (existing, institution_type, category, flags)


def test_real_estimate_warns_about_unverified_fees_and_shows_the_pg_exemption(client):
    handbook_id = load_real_fees(client)
    app = make_application(client, handbook_id, institution_type="private_self_financing",
                           has_existing_aicte_approval=True, category="new_course")
    estimate = client.post(f"/api/applications/{app['id']}/fees/estimate").json()
    assert estimate["has_unverified_fees"] is True
    notes = " ".join(estimate["assumptions"])
    assert "UNVERIFIED" in notes
    assert "postgraduate degree courses (other than MCA and Management)" in notes
    assert estimate["breakdown"][0]["page_number"] == 13


def test_all_loaded_real_rules_start_unverified(client):
    load_real_fees(client)
    assert not any(rule["verified"] for rule in client.get("/api/fee-rules").json())