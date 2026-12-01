import pytest

from app.models.enums import ProgrammeGroup
from app.schemas.requirement import ApplicabilityConditions
from app.utils_text import describe_conditions
from tests.helpers import make_application, make_handbook, make_requirement, run_with_db


def applicable_titles(client, app_id):
    return [r["title"] for r in client.get(f"/api/applications/{app_id}/requirements").json()]


def payload(**overrides):
    base = {
        "institution": {"name": "Sample Institute", "institution_type": "government", "state": "Karnataka", "city": "Bengaluru"},
        "proposed_course": "Computer Science", "course_level": "undergraduate", "programme_group": "engineering_and_technology",
        "proposed_intake": 60,
    }
    base.update(overrides)
    return base


# ---------- the question itself ----------

def test_programme_group_is_required(client):
    body = payload()
    del body["programme_group"]
    assert client.post("/api/applications", json=body).status_code == 422


def test_unknown_programme_group_is_rejected(client):
    assert client.post("/api/applications", json=payload(programme_group="spaceship")).status_code == 422


@pytest.mark.parametrize("group", [g.value for g in ProgrammeGroup])
def test_every_programme_group_is_accepted_and_returned(client, group):
    created = client.post("/api/applications", json=payload(programme_group=group))
    assert created.status_code == 201
    assert created.json()["programme_group"] == group
    assert client.get(f"/api/applications/{created.json()['id']}").json()["programme_group"] == group


def test_the_seven_handbook_groups_plus_other(client):
    assert len(ProgrammeGroup) == 8
    assert "management" in [g.value for g in ProgrammeGroup] and "other" in [g.value for g in ProgrammeGroup]


# ---------- the engine ----------

def test_requirement_for_one_group_applies_only_to_that_group(client):
    hb = make_handbook(client)
    make_requirement(client, hb["id"], title="TEST ONLY engineering rule",
                     applicability={"programme_groups": ["engineering_and_technology"]})
    engineering = make_application(client, hb["id"], programme_group="engineering_and_technology")
    management = make_application(client, hb["id"], programme_group="management")
    assert applicable_titles(client, engineering["id"]) == ["TEST ONLY engineering rule"]
    assert applicable_titles(client, management["id"]) == []


def test_requirement_can_name_several_groups(client):
    hb = make_handbook(client)
    make_requirement(client, hb["id"], applicability={"programme_groups": ["management", "computer_applications"]})
    for group, expected in [("management", 1), ("computer_applications", 1), ("design", 0), ("other", 0)]:
        app = make_application(client, hb["id"], programme_group=group)
        assert len(applicable_titles(client, app["id"])) == expected, group


def test_unrestricted_requirement_applies_to_every_group(client):
    hb = make_handbook(client)
    make_requirement(client, hb["id"], title="TEST ONLY for all groups")
    for group in ProgrammeGroup:
        app = make_application(client, hb["id"], programme_group=group.value)
        assert applicable_titles(client, app["id"]) == ["TEST ONLY for all groups"], group


def test_group_combines_with_the_other_conditions(client):
    hb = make_handbook(client)
    make_requirement(client, hb["id"], applicability={
        "programme_groups": ["engineering_and_technology"], "course_levels": ["diploma"], "existing_approval": True})
    right = make_application(client, hb["id"], course_level="diploma", has_existing_aicte_approval=True)
    wrong_level = make_application(client, hb["id"], course_level="undergraduate", has_existing_aicte_approval=True)
    wrong_group = make_application(client, hb["id"], course_level="diploma", programme_group="design",
                                   has_existing_aicte_approval=True)
    assert len(applicable_titles(client, right["id"])) == 1
    assert applicable_titles(client, wrong_level["id"]) == []
    assert applicable_titles(client, wrong_group["id"]) == []


def test_unknown_group_name_in_a_condition_is_rejected(client):
    hb = make_handbook(client)
    response = client.post("/api/requirements", json={
        "handbook_source_id": hb["id"], "category": "library", "title": "TEST ONLY", "explanation": "x test",
        "applicability": {"programme_groups": ["spaceship"]}})
    assert response.status_code == 422


def test_an_old_application_without_a_group_only_gets_unrestricted_requirements(client):
    """Applications made before the question existed have no group: they must not get group-specific rules."""
    from app.models import Application

    hb = make_handbook(client)
    make_requirement(client, hb["id"], title="TEST ONLY engineering rule",
                     applicability={"programme_groups": ["engineering_and_technology"]})
    make_requirement(client, hb["id"], title="TEST ONLY for everyone")
    app = make_application(client, hb["id"])

    def clear_group(db):
        db.get(Application, app["id"]).programme_group = None
        db.commit()

    run_with_db(client, clear_group)
    assert client.get(f"/api/applications/{app['id']}").json()["programme_group"] is None
    assert applicable_titles(client, app["id"]) == ["TEST ONLY for everyone"]


def test_database_itself_rejects_a_bad_group(client):
    from sqlalchemy.exc import IntegrityError

    from app.models import Application

    app = make_application(client)

    def corrupt(db):
        db.get(Application, app["id"]).programme_group = "spaceship"
        db.commit()

    with pytest.raises(IntegrityError):
        run_with_db(client, corrupt)


def test_conditions_are_described_in_plain_words():
    text = describe_conditions(ApplicabilityConditions(programme_groups=["engineering_and_technology"]))
    assert text == ["programme group is engineering_and_technology"]