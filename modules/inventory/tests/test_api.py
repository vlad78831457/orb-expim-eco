def test_inventory_from_mock_stocks(client):
    r = client.get("/api/inventory").json()
    rows = {(x["sku"], x["mp"]): x for x in r["rows"]}
    assert rows[("KET-01", "ozon")]["status"] == "кончается" and rows[("KET-01", "ozon")]["reorder_qty"] > 0
    assert rows[("MAT-20", "wb")]["status"] == "залежался"
    assert set(rows[("KET-01", "ozon")]["by_warehouse"]) == {"Хоругвино", "Казань"}
    assert r["total"]["running_out"] >= 2 and r["total"]["value"] > 0


def test_inventory_bad_marketplace(client):
    assert client.get("/api/inventory?mp=avito").status_code == 422
