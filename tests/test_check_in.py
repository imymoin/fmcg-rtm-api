BODY = {"sales_rep_id": "rep_1", "outlet_id": "out_1", "lat": 28.7980, "lng": 76.1325}


def test_check_in_within_geofence(client, query):
    response = client.post("/api/v1/visits/check-in", json=BODY)

    assert response.status_code == 201
    assert response.json()["distance_meters"] < 500
    assert query("SELECT count(*) FROM visits")[0][0] == 1


def test_check_in_out_of_range_is_rejected(client, query):
    response = client.post("/api/v1/visits/check-in", json={**BODY, "lat": 28.8030})

    assert response.status_code == 400
    assert response.json()["error"] == "OUT_OF_GEOFENCE"
    assert query("SELECT count(*) FROM visits")[0][0] == 0


def test_visit_shows_in_beat_plan(client, query):
    client.post("/api/v1/visits/check-in", json=BODY)
    # pin the visit to a known Monday so the assertion runs on any weekday
    query("UPDATE visits SET checked_in_at = '2026-12-14 04:30:00'")  # 10:00 IST in UTC

    plan = client.get("/api/v1/reps/rep_1/beat-plan", params={"date": "2026-12-14"}).json()

    flags = {o["id"]: o["visited_today"] for o in plan["beat"]["outlets"]}
    assert flags == {"out_1": True, "out_2": False, "out_3": False}
