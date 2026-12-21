def lamp_wb(client):
    return [x for x in client.get("/api/products/efficiency?mp=wb").json()["rows"] if x["sku"] in ("LMP12", "LMP-12")]


def test_link_by_barcode_fixes_cost_retroactively(client):
    before = lamp_wb(client)
    assert [x["status"] for x in before] == ["нет себестоимости"], "лампа на WB заведена как LMP12"
    issue = next(i for i in client.get("/api/catalog/issues").json() if i.get("article") == "LMP12")
    assert issue["suggest"] == "LMP-12"
    assert client.post("/api/catalog/link", json={"mp": "wb", "mp_id": issue["mp_id"], "sku": "LMP-12"}).json()["ok"]
    after = lamp_wb(client)
    assert [x["sku"] for x in after] == ["LMP-12"] and after[0]["status"] != "нет себестоимости"
    assert after[0]["revenue"] == before[0]["revenue"], "журнал не менялся — связь применена при чтении"
    assert not any(i.get("article") == "LMP12" for i in client.get("/api/catalog/issues").json())


def test_link_rejects_unknown(client):
    assert client.post("/api/catalog/link", json={"mp": "wb", "mp_id": "nope", "sku": "LMP-12"}).status_code == 404
    assert client.post("/api/catalog/link", json={"mp": "wb", "mp_id": "210012", "sku": "NOPE"}).status_code == 422


def test_catalog_overview(client):
    rows = {r["sku"]: r for r in client.get("/api/catalog").json()}
    assert rows["CUP-07"]["missing_on"] == ["wb"] and rows["KET-01"]["listings"]["wb"][0]["mp_id"] == "210001"
