from datetime import date

from expim.core.contracts import Fact
from expim.modules.product_efficiency import calc
from expim.modules.product_efficiency.explain import explain, rules

D = date(2026, 11, 1)


def F(kind, qty, amount, mp="ozon", sku="A", n=[0]):
    n[0] += 1
    return Fact(D, kind, sku, qty, amount, None if kind == "purchase" else mp, f"t:{n[0]}")


def test_unit_economics_by_hand():
    # закупка 10 шт по 100 и 10 по 200; продано 3 по 500 (FIFO: 3 × 100), возврат 1 (обратно по 100)
    facts = [F("purchase", 10, 1000), F("purchase", 10, 2000), F("sale", 3, 1500), F("return", 1, 500),
             F("commission", 0, 150), F("logistics", 0, 90)]
    [row] = calc.efficiency(facts, {"A": "Товар"})
    assert row.unit_cost == 100
    assert (row.net_qty, row.revenue, row.cogs) == (2, 1000, 200)
    assert row.margin == 1000 - 150 - 90 - 200 == 560
    assert round(row.margin_pct, 2) == 0.56 and row.status == "норма"


def test_loss_and_no_cost_statuses():
    loss = calc.efficiency([F("purchase", 1, 400), F("sale", 1, 500), F("logistics", 0, 200)], {})[0]
    assert loss.status == "убыток" and loss.margin == -100
    nocost = calc.efficiency([F("sale", 1, 500, sku="B")], {})[0]
    assert nocost.status == "нет себестоимости"
    assert "себестоимость неизвестна" in rules(nocost)[0]


def test_by_marketplace_split_and_cost_shared():
    facts = [F("purchase", 10, 1000), F("sale", 1, 300, mp="ozon"), F("sale", 2, 600, mp="wb")]
    rows = {r.mp: r for r in calc.efficiency(facts, {})}
    assert set(rows) == {"ozon", "wb"} and rows["wb"].cogs == 200 and rows["ozon"].unit_cost == 100
    assert calc.efficiency(facts, {}, by_mp=False)[0].revenue == 900


def test_explain_without_key_uses_rules(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    row = calc.efficiency([F("purchase", 1, 400), F("sale", 1, 500), F("logistics", 0, 200)], {})[0]
    r = explain(row)
    assert r["source"] == "rules" and any("Убыток" in x for x in r["rules"])


def test_stock_facts_do_not_change_report():
    base = [F("purchase", 1, 400), F("sale", 1, 500)]
    with_stock = base + [Fact(D, "stock", "A", 50, 0, "ozon", "s", "Казань"), Fact(D, "stock", "Z", 9, 0, "wb", "s2", "Коледино")]
    assert calc.efficiency(base, {}) == calc.efficiency(with_stock, {}), "новый вид факта старый модуль не читает"
