import json
from decimal import Decimal
from pathlib import Path

import pytest

from app.ingestion.page_index import PageIndex
from app.schemas.requirement import ApplicabilityConditions
from app.services.exceptions import NotFoundError
from app.services.seed_loader import DataError, lakh_to_rupees, load_fee_rules, load_requirements
from tests.helpers import make_application, make_handbook, run_with_db
from tests.pdf_fixtures import make_test_pdf

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "handbook_data"
REAL = json.loads((DATA_DIR / "fees_2024_27.json").read_text(encoding="utf-8"))
REAL_DOCS = json.loads((DATA_DIR / "documents_2024_27.json").read_text(encoding="utf-8"))
EDITION = REAL["handbook_edition"]


def fake_entry(**overrides):
    entry = {"name": "TEST ONLY fee", "calculation_type": "fixed", "amount_lakh": "0.15",
             "section_ref": "TEST Section 1", "page_number": 1, "evidence": ["classrooms as described"]}
    entry.update(overrides)
    return entry


def fake_requirement(**overrides):
    entry = {"title": "TEST ONLY document", "category": "documentation", "explanation": "Fake document for testing.",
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


# ---------- loading fee rules ----------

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


# ---------- loading requirements ----------

def test_requirements_load_unverified_and_reloading_changes_nothing(client):
    make_handbook(client, "TEST ONLY Edition")
    first = run_with_db(client, lambda db: load_requirements(db, "TEST ONLY Edition", [fake_requirement()]))
    second = run_with_db(client, lambda db: load_requirements(db, "TEST ONLY Edition", [fake_requirement()]))
    assert first == {"created": 1, "updated": 0, "unchanged": 0}
    assert second == {"created": 0, "updated": 0, "unchanged": 1}
    requirement = client.get("/api/requirements").json()[0]
    assert requirement["verified"] is False and requirement["category"] == "documentation"


def test_changed_requirement_loses_verification(client):
    from app.services.verification_service import mark_verified

    make_handbook(client, "TEST ONLY Edition")
    run_with_db(client, lambda db: load_requirements(db, "TEST ONLY Edition", [fake_requirement()]))
    run_with_db(client, lambda db: mark_verified(db, "requirements", [1]))
    assert client.get("/api/requirements").json()[0]["verified"] is True

    result = run_with_db(client, lambda db: load_requirements(
        db, "TEST ONLY Edition", [fake_requirement(explanation="A changed explanation.")]))
    requirement = client.get("/api/requirements").json()[0]
    assert result["updated"] == 1
    assert requirement["explanation"] == "A changed explanation."
    assert requirement["verified"] is False and requirement["verified_on"] is None


def test_requirement_with_invented_text_is_rejected_and_nothing_is_saved(client, index):
    make_handbook(client, "TEST ONLY Edition")
    entries = [fake_requirement(title="TEST ONLY good"),
               fake_requirement(title="TEST ONLY bad", evidence=["a document the book never mentions"])]
    with pytest.raises(DataError) as error:
        run_with_db(client, lambda db: load_requirements(db, "TEST ONLY Edition", entries, index))
    assert "TEST ONLY bad" in str(error.value)
    assert client.get("/api/requirements").json() == []


def test_requirement_with_unknown_category_is_rejected(client):
    make_handbook(client, "TEST ONLY Edition")
    with pytest.raises(DataError):
        run_with_db(client, lambda db: load_requirements(db, "TEST ONLY Edition", [fake_requirement(category="spaceships")]))


def test_duplicate_requirement_titles_are_rejected(client):
    make_handbook(client, "TEST ONLY Edition")
    with pytest.raises(DataError):
        run_with_db(client, lambda db: load_requirements(db, "TEST ONLY Edition", [fake_requirement(), fake_requirement()]))


def test_requirement_without_a_page_reference_is_rejected(client):
    make_handbook(client, "TEST ONLY Edition")
    with pytest.raises(DataError):
        run_with_db(client, lambda db: load_requirements(db, "TEST ONLY Edition", [fake_requirement(page_number=None)]))


# ---------- the real fee data file ----------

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


# ---------- the real document data file ----------

DOCS = REAL_DOCS["requirements"]
TYPES = ["government", "government_aided", "private_self_financing", "central_or_state_university", "other"]


def test_real_documents_file_is_well_formed():
    assert len(DOCS) == 28
    assert len({d["title"] for d in DOCS}) == len(DOCS)
    for doc in DOCS:
        assert doc["category"] == "documentation"
        assert doc["section_ref"] and doc["evidence"] and doc["where_to_look"] and len(doc["explanation"]) > 20
        assert doc["page_number"] in {77, 78, 79, 81, 82}
        assert "verified" not in doc, "data files must never pre-verify entries"
        ApplicabilityConditions(**doc["applicability"])


def test_conditional_documents_carry_a_note_for_the_reviewer():
    for doc in DOCS:
        if doc["title"].startswith(("Only if", "If ")):
            assert doc["interpretation_note"], doc["title"]


def load_real_docs(client):
    make_handbook(client, EDITION)
    run_with_db(client, lambda db: load_requirements(db, EDITION, DOCS))
    return client.get("/api/handbooks").json()[0]["id"]


def checklist_titles(client, handbook_id, **kwargs):
    app = make_application(client, handbook_id, **kwargs)
    result = client.post(f"/api/applications/{app['id']}/checklist/generate").json()
    assert {item["item_type"] for item in result["items"]} <= {"document"}
    return [item["requirement"]["title"] for item in result["items"]]


def test_a_new_institution_gets_the_annexure_1_documents(client):
    handbook_id = load_real_docs(client)
    titles = checklist_titles(client, handbook_id, has_existing_aicte_approval=False)
    assert len(titles) == 23
    assert "Building plan of the institution (two copies)" in titles
    assert "Video recording of the institute and its facilities (about 30 minutes, on YouTube)" in titles
    assert not any("Affidavit 8" in t for t in titles)


def test_an_existing_institution_adding_a_course_gets_exactly_three_documents(client):
    handbook_id = load_real_docs(client)
    titles = checklist_titles(client, handbook_id, has_existing_aicte_approval=True, category="new_course")
    assert titles == [
        "No Objection Certificate from the affiliating University / Board (Format 2)",
        "Resolution of the Trust / Society / Company approving the new programme or level (Format 3)",
        "No Objection Certificate from the State Government, if applicable (obtain before the session starts)",
    ]


def test_an_existing_institution_increasing_intake_gets_exactly_two_documents(client):
    handbook_id = load_real_docs(client)
    titles = checklist_titles(client, handbook_id, has_existing_aicte_approval=True, category="increase_intake")
    assert titles == [
        "Affidavit 8 on stamp paper (not applicable for Extended EoA)",
        "Resolution approving additional course(s) or division(s) and allocation of land, building and funds (Format 3)",
    ]


def test_document_lists_do_not_depend_on_institution_type_or_special_flags(client):
    """The handbook's document lists depend on new/existing and the kind of application, not on type."""
    handbook_id = load_real_docs(client)
    for institution_type in TYPES:
        assert len(checklist_titles(client, handbook_id, institution_type=institution_type,
                                    has_existing_aicte_approval=False)) == 23
        assert len(checklist_titles(client, handbook_id, institution_type=institution_type,
                                    has_existing_aicte_approval=True, category="new_course")) == 3
        assert len(checklist_titles(client, handbook_id, institution_type=institution_type,
                                    has_existing_aicte_approval=True, category="increase_intake")) == 2
    assert len(checklist_titles(client, handbook_id, has_existing_aicte_approval=False, exclusively_for_women=True,
                                in_special_region=True)) == 23


def test_new_and_existing_institutions_never_share_a_document(client):
    handbook_id = load_real_docs(client)
    new = set(checklist_titles(client, handbook_id, has_existing_aicte_approval=False))
    new_course = set(checklist_titles(client, handbook_id, has_existing_aicte_approval=True, category="new_course"))
    increase = set(checklist_titles(client, handbook_id, has_existing_aicte_approval=True, category="increase_intake"))
    assert not (new & new_course) and not (new & increase) and not (new_course & increase)


def test_every_real_document_is_reachable_by_some_kind_of_institution(client):
    """No entry is dead data that nobody would ever see."""
    handbook_id = load_real_docs(client)
    seen = set()
    for kwargs in (dict(has_existing_aicte_approval=False),
                   dict(has_existing_aicte_approval=True, category="new_course"),
                   dict(has_existing_aicte_approval=True, category="increase_intake")):
        seen |= set(checklist_titles(client, handbook_id, **kwargs))
    assert seen == {d["title"] for d in DOCS}


def test_documents_appear_in_the_document_checklist_and_not_the_infrastructure_one(client):
    handbook_id = load_real_docs(client)
    app = make_application(client, handbook_id, has_existing_aicte_approval=True, category="new_course")
    client.post(f"/api/applications/{app['id']}/checklist/generate")
    docs = client.get(f"/api/applications/{app['id']}/checklist?item_type=document").json()
    infra = client.get(f"/api/applications/{app['id']}/checklist?item_type=infrastructure").json()
    assert docs["summary"]["total"] == 3 and infra["summary"]["total"] == 0


def test_all_loaded_real_documents_start_unverified_and_cite_their_page(client):
    load_real_docs(client)
    for requirement in client.get("/api/requirements").json():
        assert requirement["verified"] is False
        assert requirement["section_ref"] and requirement["page_number"]


def test_fees_and_documents_can_both_be_loaded_for_the_same_edition(client):
    make_handbook(client, EDITION)
    run_with_db(client, lambda db: load_fee_rules(db, EDITION, REAL["fee_rules"]))
    run_with_db(client, lambda db: load_requirements(db, EDITION, DOCS))
    handbook_id = client.get("/api/handbooks").json()[0]["id"]
    app = make_application(client, handbook_id, institution_type="private_self_financing",
                           has_existing_aicte_approval=True, category="new_course")
    assert client.post(f"/api/applications/{app['id']}/fees/estimate").json()["total_inr"] == 350000.0
    assert client.post(f"/api/applications/{app['id']}/checklist/generate").json()["summary"]["total"] == 3