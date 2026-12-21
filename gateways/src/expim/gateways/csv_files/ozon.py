"""Ozon: «Отчёт о реализации» (упрощённо). Одна строка — операция по артикулу за день."""
from pathlib import Path

from expim.core.contracts import Fact, Product
from ._csv import day, need, num, rows

COLS = ["Дата", "Артикул", "Наименование", "Тип операции", "Количество", "Сумма", "Комиссия", "Логистика"]


def read(path: str | Path) -> tuple[list[Fact], list[Product]]:
    facts, products, name = [], {}, Path(path).name
    for i, r in rows(path):
        need(r, COLS, name)
        src, d, sku = f"{name}:{i}", day(r["Дата"]), r["Артикул"]
        products[sku] = Product(sku, r["Наименование"])
        kind = {"Продажа": "sale", "Возврат": "return"}.get(r["Тип операции"])
        if kind is None:
            raise ValueError(f"{src}: тип операции {r['Тип операции']!r} — ждём Продажа или Возврат")
        qty = int(num(r["Количество"]))
        facts.append(Fact(d, kind, sku, qty, abs(num(r["Сумма"])), "ozon", src))
        if num(r["Комиссия"]):
            facts.append(Fact(d, "commission", sku, 0, abs(num(r["Комиссия"])), "ozon", src + "#commission"))
        if num(r["Логистика"]):
            facts.append(Fact(d, "logistics", sku, 0, abs(num(r["Логистика"])), "ozon", src + "#logistics"))
    return facts, list(products.values())
