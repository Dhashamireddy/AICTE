from tests.helpers import make_application, make_handbook, make_requirement


def test_create_unverified_requirement(client):
    hb = make_handbook(client)
    req = make_requirement(client, hb["id"])
    assert req["verified"] is False
    assert req["verification_status"] == "unverified"


def test_create_verified_requirement_with_source(client):
    hb = make_handbook(client)
    req = make_requirement(
        client, hb["id"], verified=True, section_ref="TEST Section 1.1", page_number=12, verified_on="2026-01-15"
    )
    assert req["verification_status"] == "verified"
    assert req["page_number"] == 12


def test_verified_requirement_without_page_is_rejected(client):
    hb = make_handbook(client)
    response = client.post(
        "/api/requirements",
        json={
            "handbook_source_id": hb["id"],
            "category": "library",
            "title": "TEST ONLY",
            "explanation": "x test",
            "verified": True,
        },
    )
    assert response.status_code == 422


def test_requirement_for_unknown_handbook_is_404(client):
    response = client.post(
        "/api/requirements",
        json={"handbook_source_id": 99, "category": "library", "title": "TEST ONLY", "explanation": "x test"},
    )
    assert response.status_code == 404


def test_list_requirements_filtered_by_handbook(client):
    a = make_handbook(client, "TEST ONLY Edition A")
    b = make_handbook(client, "TEST ONLY Edition B")
    make_requirement(client, a["id"])
    make_requirement(client, b["id"])
    result = client.get(f"/api/requirements?handbook_source_id={a['id']}").json()
    assert len(result) == 1


def test_application_without_handbook_gets_409(client):
    app = make_application(client)
    response = client.get(f"/api/applications/{app['id']}/requirements")
    assert response.status_code == 409


def test_engine_empty_conditions_apply_to_everyone(client):
    hb = make_handbook(client)
    make_requirement(client, hb["id"])
    app = make_application(client, hb["id"])
    assert len(client.get(f"/api/applications/{app['id']}/requirements").json()) == 1


def test_engine_filters_by_course_level(client):
    hb = make_handbook(client)
    make_requirement(client, hb["id"], title="TEST ONLY diploma only", applicability={"course_levels": ["diploma"]})
    make_requirement(client, hb["id"], title="TEST ONLY everyone")
    ug = make_application(client, hb["id"], course_level="undergraduate")
    dip = make_application(client, hb["id"], course_level="diploma")
    assert len(client.get(f"/api/applications/{ug['id']}/requirements").json()) == 1
    assert len(client.get(f"/api/applications/{dip['id']}/requirements").json()) == 2


def test_engine_filters_by_institution_type(client):
    hb = make_handbook(client)
    make_requirement(client, hb["id"], applicability={"institution_types": ["private_self_financing"]})
    gov = make_application(client, hb["id"], institution_type="government")
    priv = make_application(client, hb["id"], institution_type="private_self_financing")
    assert client.get(f"/api/applications/{gov['id']}/requirements").json() == []
    assert len(client.get(f"/api/applications/{priv['id']}/requirements").json()) == 1


def test_engine_never_mixes_handbook_editions(client):
    old = make_handbook(client, "TEST ONLY Old Edition")
    new = make_handbook(client, "TEST ONLY New Edition")
    make_requirement(client, old["id"], title="TEST ONLY old rule")
    make_requirement(client, new["id"], title="TEST ONLY new rule")
    app = make_application(client, new["id"])
    titles = [r["title"] for r in client.get(f"/api/applications/{app['id']}/requirements").json()]
    assert titles == ["TEST ONLY new rule"]