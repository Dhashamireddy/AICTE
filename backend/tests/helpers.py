"""Shared helpers for tests. All data here is FAKE test data, not real AICTE rules."""


def make_handbook(client, name="TEST ONLY Edition A"):
    return client.post("/api/handbooks", json={"edition_name": name}).json()


def make_application(client, handbook_id=None, course_level="undergraduate", institution_type="government"):
    payload = {
        "institution": {
            "name": "Sample Institute",
            "institution_type": institution_type,
            "state": "Karnataka",
            "city": "Bengaluru",
        },
        "proposed_course": "Computer Science",
        "course_level": course_level,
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