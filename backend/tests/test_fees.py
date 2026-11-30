from tests.helpers import make_application, make_fee_rule, make_handbook

VERIFIED = {"verified": True, "section_ref": "TEST Section 9", "page_number": 7, "verified_on": "2026-01-15"}


def estimate(client, application_id):
    return client.post(f"/api/applications/{application_id}/fees/estimate")


# ---------- fee rules ----------

def test_create_fee_rule_defaults_to_unverified(client):
    hb = make_handbook(client)
    rule = make_fee_rule(client, hb["id"])
    assert rule["verification_status"] == "unverified"
    assert rule["amount_inr"] == 1000.0


def test_verified_fee_rule_needs_source(client):
    hb = make_handbook(client)
    response = client.post(
        "/api/fee-rules",
        json={"handbook_source_id": hb["id"], "name": "TEST ONLY", "calculation_type": "fixed",
              "amount_inr": 10, "verified": True},
    )
    assert response.status_code == 422


def test_negative_amount_rejected(client):
    hb = make_handbook(client)
    response = client.post(
        "/api/fee-rules",
        json={"handbook_source_id": hb["id"], "name": "TEST ONLY", "calculation_type": "fixed", "amount_inr": -5},
    )
    assert response.status_code == 422


def test_more_than_two_decimals_rejected(client):
    hb = make_handbook(client)
    response = client.post(
        "/api/fee-rules",
        json={"handbook_source_id": hb["id"], "name": "TEST ONLY", "calculation_type": "fixed", "amount_inr": 10.555},
    )
    assert response.status_code == 422


def test_fee_rule_unknown_handbook_404(client):
    response = client.post(
        "/api/fee-rules",
        json={"handbook_source_id": 99, "name": "TEST ONLY", "calculation_type": "fixed", "amount_inr": 10},
    )
    assert response.status_code == 404


def test_list_fee_rules_filtered_by_handbook(client):
    a = make_handbook(client, "TEST ONLY A")
    b = make_handbook(client, "TEST ONLY B")
    make_fee_rule(client, a["id"])
    make_fee_rule(client, b["id"])
    assert len(client.get(f"/api/fee-rules?handbook_source_id={a['id']}").json()) == 1


# ---------- calculation ----------

def test_fixed_fee_total(client):
    hb = make_handbook(client)
    make_fee_rule(client, hb["id"], amount_inr=1000)
    make_fee_rule(client, hb["id"], name="TEST ONLY second", amount_inr=250.50)
    app = make_application(client, hb["id"])
    body = estimate(client, app["id"]).json()
    assert body["total_inr"] == 1250.5
    assert len(body["breakdown"]) == 2


def test_per_seat_fee_multiplies_by_intake(client):
    hb = make_handbook(client)
    make_fee_rule(client, hb["id"], calculation_type="per_intake_seat", amount_inr=99.99)
    app = make_application(client, hb["id"])  # intake is 60
    body = estimate(client, app["id"]).json()
    line = body["breakdown"][0]
    assert line["quantity"] == 60
    assert line["line_total_inr"] == 5999.4
    assert body["total_inr"] == 5999.4
    assert any("proposed intake of 60" in a for a in body["assumptions"])


def test_unverified_fees_are_flagged(client):
    hb = make_handbook(client)
    make_fee_rule(client, hb["id"])
    app = make_application(client, hb["id"])
    body = estimate(client, app["id"]).json()
    assert body["has_unverified_fees"] is True
    assert any("UNVERIFIED" in a for a in body["assumptions"])


def test_all_verified_fees_not_flagged(client):
    hb = make_handbook(client)
    make_fee_rule(client, hb["id"], **VERIFIED)
    app = make_application(client, hb["id"])
    body = estimate(client, app["id"]).json()
    assert body["has_unverified_fees"] is False
    assert body["breakdown"][0]["page_number"] == 7


def test_fee_rule_applicability_filters(client):
    hb = make_handbook(client)
    make_fee_rule(client, hb["id"], name="TEST ONLY diploma fee", applicability={"course_levels": ["diploma"]})
    ug = make_application(client, hb["id"], course_level="undergraduate")
    assert estimate(client, ug["id"]).json()["total_inr"] == 0.0


def test_estimate_never_mixes_handbook_editions(client):
    old = make_handbook(client, "TEST ONLY Old")
    new = make_handbook(client, "TEST ONLY New")
    make_fee_rule(client, old["id"], amount_inr=5000)
    make_fee_rule(client, new["id"], amount_inr=700)
    app = make_application(client, new["id"])
    assert estimate(client, app["id"]).json()["total_inr"] == 700.0


def test_no_rules_gives_zero_with_clear_warning(client):
    hb = make_handbook(client)
    app = make_application(client, hb["id"])
    body = estimate(client, app["id"]).json()
    assert body["total_inr"] == 0.0
    assert any("NOT a real estimate" in a for a in body["assumptions"])


def test_estimate_without_handbook_is_409(client):
    app = make_application(client)
    assert estimate(client, app["id"]).status_code == 409


def test_estimate_for_missing_application_is_404(client):
    assert estimate(client, 999).status_code == 404


# ---------- saved estimates ----------

def test_get_estimate_before_calculating_is_404(client):
    hb = make_handbook(client)
    app = make_application(client, hb["id"])
    assert client.get(f"/api/applications/{app['id']}/fees/estimate").status_code == 404


def test_get_returns_latest_estimate(client):
    hb = make_handbook(client)
    make_fee_rule(client, hb["id"], amount_inr=100)
    app = make_application(client, hb["id"])
    estimate(client, app["id"])
    make_fee_rule(client, hb["id"], name="TEST ONLY extra", amount_inr=50)
    second = estimate(client, app["id"]).json()
    latest = client.get(f"/api/applications/{app['id']}/fees/estimate").json()
    assert latest["id"] == second["id"]
    assert latest["total_inr"] == 150.0



def test_rule_notes_from_the_handbook_appear_in_the_assumptions(client):
    hb = make_handbook(client)
    make_fee_rule(client, hb["id"], name="TEST ONLY noted fee", description="TEST NOTE: check the exemption.")
    app = make_application(client, hb["id"])
    notes = " ".join(estimate(client, app["id"]).json()["assumptions"])
    assert "TEST ONLY noted fee" in notes and "TEST NOTE: check the exemption." in notes