import json

import pytest

from conftest import FIXTURES
from expim.gateways import json_files


def test_task_data_maps_marketplace_ids():
    products, listings, facts = json_files.read(FIXTURES / "zadanie")
    assert {(x.mp, x.mp_id, x.sku) for x in listings} >= {("ozon", "OZ-1001", "A"), ("wb", "77001", "A")}, "разные id — один товар"
    sales = [f for f in facts if f.kind == "sale"]
    assert [(f.mp, f.sku, f.qty, f.amount) for f in sales] == [("ozon", "A", 2, 3000), ("wb", "A", 1, 1500), ("ozon", "B", 2, 2400)]
    ads = [f for f in facts if f.kind == "ads"]
    assert sum(f.amount for f in ads) == 330 and {str(f.day) for f in ads} == {"2026-12-05", "2026-12-06", "2026-12-07"}


def test_unknown_marketplace_id_rejected(tmp_path):
    for name in ("products.json", "receipts.json", "expenses.json"):
        (tmp_path / name).write_text((FIXTURES / "zadanie" / name).read_text(encoding="utf-8"), encoding="utf-8")
    (tmp_path / "sales.json").write_text(json.dumps([{"id": "X", "date": "2026-12-05", "mp": "wb", "mp_id": "OZ-1001", "qty": 1, "price": 1}]))
    with pytest.raises(ValueError, match="нет товара с id OZ-1001 на wb"):
        json_files.read(tmp_path)
