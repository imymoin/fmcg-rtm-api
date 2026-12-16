class FakeLLM:
    def complete_json(self, system, user):
        return {"items": [{"sku_code": "SKU-TEA-500G", "qty": 10},
                          {"sku_code": "SKU-MADE-UP", "qty": 2}],
                "unmatched": []}


def test_parse_note_drops_invented_skus(client):
    client.app.state.note_parser._llm = FakeLLM()

    response = client.post("/api/v1/orders/parse-note", json={"note": "10 packs of tea"})

    assert response.status_code == 200
    assert response.json()["items"] == [{"sku_code": "SKU-TEA-500G", "qty": 10}]
    assert "SKU-MADE-UP" in response.json()["unmatched"][0]


def test_parse_note_without_key_returns_503(client):
    response = client.post("/api/v1/orders/parse-note", json={"note": "tea"})
    assert response.status_code == 503
    assert response.json()["error"] == "LLM_NOT_CONFIGURED"
