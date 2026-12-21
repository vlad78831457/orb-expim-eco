"""FIFO на данных задания и на краях: поступление задним числом, недостача, возврат."""
from datetime import date

from expim.core import fifo
from expim.core.contracts import Fact

D = lambda d: date(2026, 12, d)


def P(day, sku, qty, price, n):
    return Fact(D(day), "purchase", sku, qty, qty * price, None, f"r{n}")


def S(day, mp, sku, qty, price, n):
    return Fact(D(day), "sale", sku, qty, qty * price, mp, f"s{n}")


TASK = [P(1, "A", 1, 800, 1), P(3, "A", 3, 1000, 2), P(4, "B", 5, 600, 3),
        S(5, "ozon", "A", 2, 1500, 1), S(6, "wb", "A", 1, 1500, 2), S(7, "ozon", "B", 2, 1200, 3)]


def test_task_data_fifo():
    res = fifo.run(TASK)
    assert fifo.cogs(res) == {("A", "ozon"): 1800, ("A", "wb"): 1000, ("B", "ozon"): 1200}
    ozon_a = [(a.lot_source, a.qty, a.unit_cost) for a in res.allocs if a.sale_source == "s1"]
    assert ozon_a == [("r1", 1, 800), ("r2", 1, 1000)], "сначала партия 01.12 по 800, потом 03.12 по 1000"
    assert {(x.sku, x.left, x.unit_cost) for x in res.stock()} == {("A", 1, 1000), ("B", 3, 600)}
    assert sum(x.left * x.unit_cost for x in res.stock()) == 2800 and res.problems == []


def test_backdated_receipt_changes_cost():
    cheap = P(2, "A", 5, 500, 9)  # поступление задним числом, раньше продаж
    res = fifo.run(TASK + [cheap])
    assert fifo.cogs(res)[("A", "ozon")] == 800 + 500, "теперь вторая штука — из партии 02.12 по 500"
    assert fifo.cogs(res)[("A", "wb")] == 500


def test_shortage_flagged_not_negative():
    res = fifo.run(TASK + [S(8, "wb", "B", 10, 1200, 4)])
    assert fifo.cogs(res)[("B", "wb")] is None, "себестоимость неполная — не ноль"
    assert res.problems and "не хватило 7 шт" in res.problems[0]
    assert all(x.left >= 0 for x in res.lots)


def test_sale_cannot_take_future_lot_and_period_filter():
    res = fifo.run([S(1, "ozon", "A", 1, 1500, 1), P(2, "A", 1, 800, 1)])
    assert res.problems, "партия пришла позже продажи"
    res = fifo.run(TASK)
    assert fifo.cogs(res, D(6), D(6)) == {("A", "wb"): 1000}
    left = {}
    for x in fifo.run(TASK, upto=D(4)).stock():
        left[x.sku] = left.get(x.sku, 0) + x.left
    assert left == {"A": 4, "B": 5}, "остаток на дату"


def test_return_puts_units_back_at_sold_cost():
    ret = Fact(D(9), "return", "A", 1, 1500, "ozon", "ret1")
    res = fifo.run(TASK + [ret])
    assert fifo.cogs(res)[("A", "ozon")] == 1800 - 1000, "вернулась последняя проданная — из партии по 1000"
    assert {(x.sku, x.left) for x in res.stock()} == {("A", 2), ("B", 3)}
