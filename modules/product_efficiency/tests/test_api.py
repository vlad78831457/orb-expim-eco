def test_efficiency_report_and_loss_found(client):
    r = client.get("/api/products/efficiency").json()
    assert r["rows"] and r["total"]["revenue"] > 0
    assert "MAT-20" in {x["sku"] for x in r["rows"] if x["status"] == "убыток"}, "коврик с тяжёлой логистикой"
    assert all(x["mp"] == "wb" for x in client.get("/api/products/efficiency?mp=wb").json()["rows"])


def test_bad_marketplace_422_and_unknown_sku_404(client):
    assert client.get("/api/products/efficiency?mp=avito").status_code == 422
    assert client.get("/api/products/NOPE/explain").status_code == 404


def test_csv_for_sheets_and_explain(client):
    assert client.get("/api/products/efficiency.csv").text.splitlines()[0].startswith("sku,name,mp")
    assert client.get("/api/products/MAT-20/explain?mp=ozon").json()["rules"]
