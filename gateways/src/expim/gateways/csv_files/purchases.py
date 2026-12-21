"""Закупки и поступления (общие для всех площадок): дата, артикул, количество, цена за штуку."""
from pathlib import Path

from expim.core.contracts import Fact
from ._csv import day, need, num, rows

COLS = ["Дата", "Артикул", "Количество", "Цена закупки"]


def read(path: str | Path) -> tuple[list[Fact], list]:
    facts, name = [], Path(path).name
    for i, r in rows(path):
        need(r, COLS, name)
        qty = int(num(r["Количество"]))
        facts.append(Fact(day(r["Дата"]), "purchase", r["Артикул"], qty, qty * num(r["Цена закупки"]), None, f"{name}:{i}"))
    return facts, []
