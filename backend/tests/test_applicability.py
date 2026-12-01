"""Tests for the richer conditions: existing approval and institution attributes.

The scenario mirrors Table 1.1 of the handbook: one group of institutions (government,
special regions, women-only, PwBD) pays a lower fee, and ALL OTHERS pay the higher one.
All requirement/fee data here is FAKE test data.
"""
from tests.helpers import make_application, make_fee_rule, make_handbook, make_requirement

CONCESSIONAL = ["government", "special_region", "women_only", "pwbd_only"]


def applicable_titles(client, app_id):
    return [r["title"] for r in client.get(f"/api/applications/{app_id}/requirements").json()]


# ---------- existing approval ----------

def test_existing_approval_condition_separates_new_from_existing_institutions(client):
    hb = make_handbook(client)
    make_requirement(client, hb["id"], title="TEST ONLY for new institutions", applicability={"existing_approval": False})
    make_requirement(client, hb["id"], title="TEST ONLY for existing institutions", applicability={"existing_approval": True})
    new_inst = make_application(client, hb["id"], has_existing_aicte_approval=False)
    existing = make_application(client, hb["id"], has_existing_aicte_approval=True)
    assert applicable_titles(client, new_inst["id"]) == ["TEST ONLY for new institutions"]
    assert applicable_titles(client, existing["id"]) == ["TEST ONLY for existing institutions"]


def test_no_existing_approval_condition_means_both(client):
    hb = make_handbook(client)
    make_requirement(client, hb["id"], title="TEST ONLY for everyone")
    for flag in (True, False):
        app = make_application(client, hb["id"], has_existing_aicte_approval=flag)
        assert applicable_titles(client, app["id"]) == ["TEST ONLY for everyone"]


# ---------- attributes ----------

def two_fee_rules(client, hb_id):
    """A lower fee for the concessional group and a higher fee for everyone else."""
    make_fee_rule(client, hb_id, name="TEST ONLY lower fee", amount_inr=100,
                  applicability={"any_of_attributes": CONCESSIONAL})
    make_fee_rule(client, hb_id, name="TEST ONLY higher fee", amount_inr=1000,
                  applicability={"none_of_attributes": CONCESSIONAL})


def fee_total(client, app_id):
    return client.post(f"/api/applications/{app_id}/fees/estimate").json()["total_inr"]


def test_government_institution_gets_the_lower_fee(client):
    hb = make_handbook(client)
    two_fee_rules(client, hb["id"])
    assert fee_total(client, make_application(client, hb["id"], institution_type="government")["id"]) == 100.0


def test_private_institution_gets_the_higher_fee(client):
    hb = make_handbook(client)
    two_fee_rules(client, hb["id"])
    app = make_application(client, hb["id"], institution_type="private_self_financing")
    assert fee_total(client, app["id"]) == 1000.0


def test_each_special_attribute_moves_a_private_institution_to_the_lower_fee(client):
    hb = make_handbook(client)
    two_fee_rules(client, hb["id"])
    for flag in ("in_special_region", "exclusively_for_women", "exclusively_for_pwbd"):
        app = make_application(client, hb["id"], institution_type="private_self_financing", **{flag: True})
        assert fee_total(client, app["id"]) == 100.0, flag


def test_government_aided_and_minority_style_institutions_are_not_concessional(client):
    hb = make_handbook(client)
    two_fee_rules(client, hb["id"])
    app = make_application(client, hb["id"], institution_type="government_aided")
    assert fee_total(client, app["id"]) == 1000.0


def test_exactly_one_of_the_two_fees_ever_applies(client):
    hb = make_handbook(client)
    two_fee_rules(client, hb["id"])
    for institution_type in ("government", "government_aided", "private_self_financing",
                             "central_or_state_university", "other"):
        app = make_application(client, hb["id"], institution_type=institution_type)
        lines = client.post(f"/api/applications/{app['id']}/fees/estimate").json()["breakdown"]
        assert len(lines) == 1, institution_type


def test_central_or_state_university_attribute_comes_from_the_type(client):
    hb = make_handbook(client)
    make_requirement(client, hb["id"], title="TEST ONLY universities",
                     applicability={"any_of_attributes": ["central_or_state_university"]})
    uni = make_application(client, hb["id"], institution_type="central_or_state_university")
    private = make_application(client, hb["id"], institution_type="private_self_financing")
    assert applicable_titles(client, uni["id"]) == ["TEST ONLY universities"]
    assert applicable_titles(client, private["id"]) == []


def test_all_conditions_must_pass_together(client):
    hb = make_handbook(client)
    make_requirement(client, hb["id"], title="TEST ONLY narrow rule",
                     applicability={"existing_approval": True, "course_levels": ["diploma"],
                                    "none_of_attributes": ["women_only"]})
    ok = make_application(client, hb["id"], course_level="diploma", has_existing_aicte_approval=True)
    wrong_level = make_application(client, hb["id"], course_level="undergraduate", has_existing_aicte_approval=True)
    women = make_application(client, hb["id"], course_level="diploma", has_existing_aicte_approval=True,
                             exclusively_for_women=True)
    assert applicable_titles(client, ok["id"]) == ["TEST ONLY narrow rule"]
    assert applicable_titles(client, wrong_level["id"]) == []
    assert applicable_titles(client, women["id"]) == []


# ---------- validation and storage ----------

def test_unknown_attribute_name_is_rejected(client):
    hb = make_handbook(client)
    response = client.post("/api/requirements", json={
        "handbook_source_id": hb["id"], "category": "library", "title": "TEST ONLY", "explanation": "x test",
        "applicability": {"any_of_attributes": ["spaceship"]},
    })
    assert response.status_code == 422


def test_institution_flags_are_saved_and_returned(client):
    app = make_application(client, in_special_region=True, exclusively_for_women=True)
    institution = client.get(f"/api/applications/{app['id']}").json()["institution"]
    assert institution["in_special_region"] is True
    assert institution["exclusively_for_women"] is True
    assert institution["exclusively_for_pwbd"] is False


def test_new_university_type_is_accepted_and_old_placeholder_is_not(client):
    assert make_application(client, institution_type="central_or_state_university")["id"]
    bad = client.post("/api/applications", json={
        "institution": {"name": "Sample Institute", "institution_type": "university_department",
                        "state": "Karnataka", "city": "Bengaluru"},
        "proposed_course": "Computer Science", "course_level": "undergraduate",
        "programme_group": "engineering_and_technology", "proposed_intake": 60,
    })
    assert bad.status_code == 422