"""Wildberries: «Еженедельный отчёт о реализации» (упрощённо, названия колонок — как в отчёте WB)."""
from pathlib import Path

from expim.core.contracts import Fact, Product
from ._csv import day, need, num, rows

COLS = ["Дата продажи", "Артикул поставщика", "Предмет", "Обоснование для оплаты", "Кол-во",
        "Вайлдберриз реализовал Товар (Пр)", "Вознаграждение Вайлдберриз (ВВ)", "Услуги по доставке товара покупателю"]


def read(path: str | Path) -> tuple[list[Fact], list[Product]]:
    facts, products, name = [], {}, Path(path).name
    for i, r in rows(path):
        need(r, COLS, name)
        src, sku = f"{name}:{i}", r["Артикул поставщика"]
        d = day(r["Дата продажи"])
        products[sku] = Product(sku, r["Предмет"])
        op = r["Обоснование для оплаты"]
        if op == "Логистика":
            facts.append(Fact(d, "logistics", sku, 0, abs(num(r["Услуги по доставке товара покупателю"])), "wb", src))
            continue
        kind = {"Продажа": "sale", "Возврат": "return"}.get(op)
        if kind is None:
            raise ValueError(f"{src}: обоснование {op!r} — ждём Продажа, Возврат или Логистика")
        facts.append(Fact(d, kind, sku, int(num(r["Кол-во"])), abs(num(r["Вайлдберриз реализовал Товар (Пр)"])), "wb", src))
        if num(r["Вознаграждение Вайлдберриз (ВВ)"]):
            facts.append(Fact(d, "commission", sku, 0, abs(num(r["Вознаграждение Вайлдберриз (ВВ)"])), "wb", src + "#commission"))
    return facts, list(products.values())
