URL = "/api/v1/reps/rep_1/beat-plan"


def test_beat_plan_sorted_by_distance(client):
    response = client.get(URL, params={"date": "2026-12-14", "lat": 28.8055, "lng": 76.1295})

    assert response.status_code == 200
    body = response.json()
    assert body["day_of_week"] == "MONDAY"
    outlets = body["beat"]["outlets"]
    assert [o["id"] for o in outlets] == ["out_3", "out_2", "out_1"]
    assert outlets[0]["distance_from_rep_meters"] == 0


def test_no_beat_that_day_and_unknown_rep(client):
    empty = client.get(URL, params={"date": "2026-12-15"})
    assert empty.status_code == 200 and empty.json()["beat"] is None

    missing = client.get("/api/v1/reps/nobody/beat-plan", params={"date": "2026-12-14"})
    assert missing.status_code == 404
    assert missing.json()["error"] == "REP_NOT_FOUND"


def test_lat_without_lng_is_rejected(client):
    response = client.get(URL, params={"date": "2026-12-14", "lat": 28.8})
    assert response.status_code == 400
