from tests.helpers import make_application, make_handbook


def select(client, app_id, handbook_id):
    return client.put(f"/api/applications/{app_id}/handbook", json={"handbook_source_id": handbook_id})


def test_select_handbook_when_none_chosen(client):
    hb = make_handbook(client)
    app = make_application(client)
    response = select(client, app["id"], hb["id"])
    assert response.status_code == 200
    assert response.json()["handbook_source_id"] == hb["id"]


def test_selecting_the_same_handbook_again_is_fine(client):
    hb = make_handbook(client)
    app = make_application(client)
    select(client, app["id"], hb["id"])
    assert select(client, app["id"], hb["id"]).status_code == 200


def test_changing_to_a_different_handbook_is_conflict(client):
    a = make_handbook(client, "TEST ONLY A")
    b = make_handbook(client, "TEST ONLY B")
    app = make_application(client, a["id"])
    response = select(client, app["id"], b["id"])
    assert response.status_code == 409
    assert client.get(f"/api/applications/{app['id']}").json()["handbook_source_id"] == a["id"]


def test_unknown_handbook_is_404(client):
    app = make_application(client)
    assert select(client, app["id"], 99).status_code == 404


def test_unknown_application_is_404(client):
    hb = make_handbook(client)
    assert select(client, 999, hb["id"]).status_code == 404


def test_requirements_work_after_selecting(client):
    hb = make_handbook(client)
    app = make_application(client)
    assert client.get(f"/api/applications/{app['id']}/requirements").status_code == 409
    select(client, app["id"], hb["id"])
    assert client.get(f"/api/applications/{app['id']}/requirements").status_code == 200