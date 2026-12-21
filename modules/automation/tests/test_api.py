def test_new_product_to_buyer_over_http(client):
    r = client.post("/api/catalog/products", json={"sku": "TREE-01", "name": "Ёлка 150 см"})
    assert r.status_code == 201 and r.json()["missing_on"] == ["ozon", "wb"]
    assert client.post("/api/catalog/products", json={"sku": "TREE-01", "name": "x"}).status_code == 409
    tasks = [t for t in client.get("/api/automation/tasks?status=open").json()["tasks"] if t["sku"] == "TREE-01"]
    assert {t["role"] for t in tasks} == {"analyst", "sales"}
    watch = next(t for t in tasks if t["role"] == "analyst")
    nxt = client.post(f"/api/automation/tasks/{watch['id']}/done", json={"result": "докупить"}).json()["next"]
    assert [(t["role"], t["title"]) for t in nxt] == [("buyer", "Докупить Ёлка 150 см (TREE-01)")]
    assert client.post(f"/api/automation/tasks/{watch['id']}/done", json={"result": "докупить"}).status_code == 409


def test_bad_requests(client):
    assert client.post("/api/automation/tasks/9999/done", json={}).status_code == 404
    assert client.get("/api/automation/tasks?role=boss").status_code == 422
    t = client.get("/api/automation/tasks?role=analyst").json()["tasks"][0]
    assert client.post(f"/api/automation/tasks/{t['id']}/done", json={"result": "уволить"}).status_code == 422
    assert client.post("/api/catalog/products", json={"sku": "", "name": "x"}).status_code == 422


def test_rules_and_events_visible(client):
    assert {r["id"] for r in client.get("/api/automation/rules").json()} >= {"restock", "seo"}
    assert client.get("/api/automation/events").json()
