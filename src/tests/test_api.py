from fastapi.testclient import TestClient

from conftest import DEMO
from expim.app import create_app

c = TestClient(create_app(":memory:", str(DEMO)))


def test_first_run_seeds_demo():
    assert c.get("/api/health").json()["facts"] > 0


def test_modules_registry_from_manifests():
    ids = [m["id"] for m in c.get("/api/modules").json()]
    assert "product_efficiency" in ids


def test_efficiency_report_and_loss_found():
    r = c.get("/api/products/efficiency").json()
    assert r["rows"] and r["total"]["revenue"] > 0
    losses = {x["sku"] for x in r["rows"] if x["status"] == "убыток"}
    assert "MAT-20" in losses, "коврик с тяжёлой логистикой — убыточный в демо"
    assert all(x["mp"] == "wb" for x in c.get("/api/products/efficiency?mp=wb").json()["rows"])


def test_bad_marketplace_422_and_unknown_sku_404():
    assert c.get("/api/products/efficiency?mp=avito").status_code == 422
    assert c.get("/api/products/NOPE/explain").status_code == 404


def test_csv_for_sheets_and_explain():
    csv = c.get("/api/products/efficiency.csv").text
    assert csv.splitlines()[0].startswith("sku,name,mp")
    assert c.get("/api/products/MAT-20/explain?mp=ozon").json()["rules"]


def test_page_served():
    assert "Эффективность товаров" in c.get("/").text
