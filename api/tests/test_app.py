import pytest

from conftest import FIXTURES


def test_first_run_seeds_from_mock_gateways(client):
    h = client.get("/api/health").json()
    assert h["facts"] > 0 and h["gateways"] == ["ozon", "wb"]


def test_modules_found_by_manifest_with_dependencies(client):
    mods = {m["id"]: m for m in client.get("/api/modules").json()}
    assert set(mods) == {"automation", "catalog", "finance", "inventory", "product_efficiency"}
    assert mods["product_efficiency"]["depends"] == ["catalog"]
    paths = set(client.get("/openapi.json").json()["paths"])
    assert all(a.split(" ")[1] in paths for m in mods.values() for a in m["api"]), "манифест не врёт про API"


def test_sync_endpoint_idempotent_and_checks_period(client):
    r = client.post("/api/sync?from=2026-11-01&to=2026-11-30").json()
    assert r["ozon"]["new_facts"] == 0 and r["ozon"]["skipped_operations"]
    assert client.post("/api/sync?from=2026-11-30&to=2026-11-01").status_code == 422


def test_csv_upload(client):
    with open(FIXTURES / "wb-2026-11.csv", "rb") as f:
        assert client.post("/api/import", files={"file": ("wb-2026-11.csv", f)}).json()["new_facts"] > 0
    assert client.post("/api/import", files={"file": ("avito.csv", b"a\n1\n")}).status_code == 422


def test_app_refuses_unmigrated_db(tmp_path, monkeypatch):
    from expim.api.app import main
    monkeypatch.setenv("EXPIM_DB", str(tmp_path / "new.db"))
    with pytest.raises(RuntimeError, match="не подготовлена"):
        main()


def test_first_run_raises_tasks_from_signals(client):
    tasks = client.get("/api/automation/tasks").json()["tasks"]
    rules = {t["rule"] for t in tasks}
    assert {"running-out", "overstock", "loss"} <= rules, "склад и эффективность сообщили, автоматизация раздала задачи"
    assert client.post("/api/automation/signals").json() == {"inventory": 0, "product_efficiency": 0}, "повтор — без новых событий"
