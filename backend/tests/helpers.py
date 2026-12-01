"""Shared helpers for tests. All data here is FAKE test data, not real AICTE rules."""


def make_handbook(client, name="TEST ONLY Edition A"):
    return client.post("/api/handbooks", json={"edition_name": name}).json()


def make_application(client, handbook_id=None, course_level="undergraduate", institution_type="government",
                     category="new_course", programme_group="engineering_and_technology", **institution_extra):
    """institution_extra can set has_existing_aicte_approval, in_special_region,
    exclusively_for_women, exclusively_for_pwbd."""
    payload = {
        "institution": {
            "name": "Sample Institute",
            "institution_type": institution_type,
            "state": "Karnataka",
            "city": "Bengaluru",
            **institution_extra,
        },
        "category": category,
        "proposed_course": "Computer Science",
        "course_level": course_level,
        "programme_group": programme_group,
        "proposed_intake": 60,
        "handbook_source_id": handbook_id,
    }
    return client.post("/api/applications", json=payload).json()


def make_requirement(client, handbook_id, **overrides):
    payload = {
        "handbook_source_id": handbook_id,
        "category": "laboratories",
        "title": "TEST ONLY lab requirement",
        "explanation": "Fake requirement used only for testing.",
    }
    payload.update(overrides)
    response = client.post("/api/requirements", json=payload)
    assert response.status_code == 201, response.text
    return response.json()



def make_fee_rule(client, handbook_id, **overrides):
    payload = {
        "handbook_source_id": handbook_id,
        "name": "TEST ONLY fixed fee",
        "calculation_type": "fixed",
        "amount_inr": 1000,
    }
    payload.update(overrides)
    response = client.post("/api/fee-rules", json=payload)
    assert response.status_code == 201, response.text
    return response.json()



def run_with_db(client, function):
    """Runs `function(db)` against the same in-memory database the test client uses."""
    from app.database import get_db
    from app.main import app

    generator = app.dependency_overrides[get_db]()
    db = next(generator)
    try:
        return function(db)
    finally:
        generator.close()