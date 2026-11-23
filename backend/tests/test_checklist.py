from tests.helpers import make_application, make_handbook, make_requirement


def setup_basic(client):
    hb = make_handbook(client)
    make_requirement(client, hb["id"], category="laboratories", title="TEST ONLY lab")
    make_requirement(client, hb["id"], category="classrooms", title="TEST ONLY classroom")
    make_requirement(client, hb["id"], category="documentation", title="TEST ONLY document")
    make_requirement(client, hb["id"], category="eligibility", title="TEST ONLY eligibility")
    app = make_application(client, hb["id"])
    return hb, app


def test_generate_skips_eligibility_requirements(client):
    _, app = setup_basic(client)
    response = client.post(f"/api/applications/{app['id']}/checklist/generate")
    assert response.status_code == 200
    body = response.json()
    assert body["summary"]["total"] == 3
    titles = {i["requirement"]["title"] for i in body["items"]}
    assert "TEST ONLY eligibility" not in titles


def test_generate_is_idempotent_and_keeps_progress(client):
    _, app = setup_basic(client)
    first = client.post(f"/api/applications/{app['id']}/checklist/generate").json()
    item_id = first["items"][0]["id"]
    client.patch(f"/api/checklist/{item_id}", json={"status": "done"})
    second = client.post(f"/api/applications/{app['id']}/checklist/generate").json()
    assert second["summary"]["total"] == 3
    assert second["summary"]["done"] == 1


def test_generate_moves_application_to_in_progress(client):
    _, app = setup_basic(client)
    client.post(f"/api/applications/{app['id']}/checklist/generate")
    assert client.get(f"/api/applications/{app['id']}").json()["status"] == "in_progress"


def test_generate_without_handbook_is_409(client):
    app = make_application(client)
    assert client.post(f"/api/applications/{app['id']}/checklist/generate").status_code == 409


def test_generate_for_missing_application_is_404(client):
    assert client.post("/api/applications/999/checklist/generate").status_code == 404


def test_filter_by_item_type(client):
    _, app = setup_basic(client)
    client.post(f"/api/applications/{app['id']}/checklist/generate")
    infra = client.get(f"/api/applications/{app['id']}/checklist?item_type=infrastructure").json()
    docs = client.get(f"/api/applications/{app['id']}/checklist?item_type=document").json()
    assert infra["summary"]["total"] == 2
    assert docs["summary"]["total"] == 1


def test_update_status_and_notes_and_progress(client):
    _, app = setup_basic(client)
    items = client.post(f"/api/applications/{app['id']}/checklist/generate").json()["items"]
    response = client.patch(f"/api/checklist/{items[0]['id']}", json={"status": "done", "notes": "Completed"})
    assert response.status_code == 200
    assert response.json()["notes"] == "Completed"
    summary = client.get(f"/api/applications/{app['id']}/checklist").json()["summary"]
    assert summary["done"] == 1
    assert summary["percent_complete"] == 33.3


def test_update_with_invalid_status_is_422(client):
    _, app = setup_basic(client)
    items = client.post(f"/api/applications/{app['id']}/checklist/generate").json()["items"]
    assert client.patch(f"/api/checklist/{items[0]['id']}", json={"status": "finished!"}).status_code == 422


def test_update_with_empty_body_is_422(client):
    _, app = setup_basic(client)
    items = client.post(f"/api/applications/{app['id']}/checklist/generate").json()["items"]
    assert client.patch(f"/api/checklist/{items[0]['id']}", json={}).status_code == 422


def test_update_missing_item_is_404(client):
    assert client.patch("/api/checklist/999", json={"status": "done"}).status_code == 404