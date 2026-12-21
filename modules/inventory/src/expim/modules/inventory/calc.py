"""Склад: чистые функции. Остаток — последний снимок (stock) по каждому складу; скорость — чистые продажи за окно."""
import math
from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import date, timedelta

from expim.core.contracts import Fact

WINDOW = 14  # дней — окно скорости продаж
RUNNING_OUT = 14  # дней запаса меньше — «кончается»
OVERSTOCK = 90  # дней запаса больше (или продаж нет) — «залежался»
TARGET = 45  # дней запаса после закупки


@dataclass
class Row:
    sku: str
    name: str
    mp: str
    stock: int
    by_warehouse: dict
    per_day: float
    days_left: float | None
    reorder_qty: int
    stock_value: float | None
    status: str

    def as_dict(self) -> dict:
        return asdict(self)


def unit_cost(facts: list[Fact]) -> dict[str, float]:
    q, s = defaultdict(int), defaultdict(float)
    for f in facts:
        if f.kind == "purchase" and f.qty:
            q[f.sku] += f.qty
            s[f.sku] += f.amount
    return {k: s[k] / q[k] for k in q}


def inventory(facts: list[Fact], names: dict[str, str], as_of: date | None = None) -> list[Row]:
    snaps = [f for f in facts if f.kind == "stock" and (as_of is None or f.day <= as_of)]
    if not snaps:
        return []
    as_of = as_of or max(f.day for f in snaps)
    latest: dict[tuple, Fact] = {}
    for f in snaps:  # последний снимок по (площадка, склад, товар)
        k = (f.mp, f.warehouse, f.sku)
        if k not in latest or f.day > latest[k].day:
            latest[k] = f
    wh = defaultdict(dict)
    for (mp, w, sku), f in latest.items():
        wh[(sku, mp)][w or "—"] = f.qty
    since = as_of - timedelta(days=WINDOW - 1)
    sold = defaultdict(int)
    for f in facts:
        if f.kind in ("sale", "return") and since <= f.day <= as_of:
            sold[(f.sku, f.mp)] += f.qty if f.kind == "sale" else -f.qty
    costs = unit_cost(facts)
    rows = []
    for key in sorted(set(wh) | {k for k, v in sold.items() if v > 0}):
        sku, mp = key
        stock = sum(wh.get(key, {}).values())
        per_day = max(sold.get(key, 0), 0) / WINDOW
        days = stock / per_day if per_day else None
        if per_day and days < RUNNING_OUT:
            status = "нет в наличии" if stock == 0 else "кончается"
        elif stock and (days is None or days > OVERSTOCK):
            status = "залежался"
        else:
            status = "норма"
        reorder = max(0, math.ceil(per_day * TARGET - stock)) if status in ("кончается", "нет в наличии") else 0
        c = costs.get(sku)
        rows.append(Row(sku, names.get(sku, sku), mp, stock, wh.get(key, {}), round(per_day, 2),
                        None if days is None else round(days, 1), reorder, None if c is None else round(stock * c, 2), status))
    order = {"нет в наличии": 0, "кончается": 1, "залежался": 2, "норма": 3}
    return sorted(rows, key=lambda r: (order[r.status], r.days_left if r.days_left is not None else math.inf, r.sku))
