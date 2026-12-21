from datetime import date, timedelta

from expim.core.contracts import Fact
from expim.modules.inventory.calc import inventory

END = date(2026, 11, 30)
n = [0]


def F(kind, qty, sku="A", mp="ozon", day=END, wh=None, amount=0.0):
    n[0] += 1
    return Fact(day, kind, sku, qty, amount, None if kind == "purchase" else mp, f"t:{n[0]}", wh)


def sales(per_day, sku="A", mp="ozon"):
    return [F("sale", per_day, sku, mp, END - timedelta(days=i), amount=100) for i in range(14)]


def test_latest_snapshot_per_warehouse_and_days_left():
    facts = sales(2) + [F("stock", 99, wh="Казань", day=END - timedelta(days=5)), F("stock", 10, wh="Казань"),
                        F("stock", 6, wh="Хоругвино"), F("purchase", 10, amount=1000)]
    [r] = inventory(facts, {"A": "Чайник"})
    assert (r.stock, r.by_warehouse) == (16, {"Казань": 10, "Хоругвино": 6}), "берётся последний снимок, а не сумма"
    assert (r.per_day, r.days_left, r.status) == (2, 8, "кончается")
    assert r.reorder_qty == 2 * 45 - 16 and r.stock_value == 1600


def test_overstock_and_no_sales():
    rows = {r.sku: r for r in inventory(sales(1) + [F("stock", 200), F("stock", 5, sku="B")], {})}
    assert rows["A"].status == "залежался" and rows["A"].reorder_qty == 0
    assert rows["B"].status == "залежался" and rows["B"].days_left is None, "остаток без продаж"


def test_sold_out_and_returns_net():
    facts = sales(1) + [F("return", 14, day=END), F("stock", 0), F("stock", 0, sku="C")] + sales(3, sku="C")
    rows = {r.sku: r for r in inventory(facts, {})}
    assert rows["A"].per_day == 0 and rows["A"].status == "норма", "продажи минус возвраты"
    assert rows["C"].status == "нет в наличии" and rows["C"].reorder_qty == 135


def test_no_snapshots_no_rows():
    assert inventory(sales(1), {}) == []
