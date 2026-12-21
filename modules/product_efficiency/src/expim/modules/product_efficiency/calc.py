"""Юнит-экономика по артикулу. Чистые функции: факты на входе, строки отчёта на выходе — без I/O.

Себестоимость — средневзвешенная цена закупки артикула (по всем закупкам, без привязки к площадке).
"""
from collections import defaultdict
from dataclasses import dataclass

from expim.core.contracts import Fact

LOW_MARGIN = 0.10  # ниже 10 % маржи к выручке — «низкая»
READS = ("sale", "return", "commission", "logistics")  # остатки (stock) и будущие виды фактов — не читает


@dataclass
class Row:
    sku: str
    name: str
    mp: str  # ozon | wb | all
    sold: int = 0
    returned: int = 0
    revenue: float = 0.0
    commission: float = 0.0
    logistics: float = 0.0
    cogs: float = 0.0
    unit_cost: float | None = None

    @property
    def net_qty(self) -> int:
        return self.sold - self.returned

    @property
    def margin(self) -> float:
        return self.revenue - self.commission - self.logistics - self.cogs

    @property
    def margin_pct(self) -> float | None:
        return self.margin / self.revenue if self.revenue else None

    @property
    def roi(self) -> float | None:
        return self.margin / self.cogs if self.cogs else None

    @property
    def status(self) -> str:
        if self.unit_cost is None:
            return "нет себестоимости"
        if self.margin < 0:
            return "убыток"
        if (self.margin_pct or 0) < LOW_MARGIN:
            return "низкая маржа"
        return "норма"

    def as_dict(self) -> dict:
        r = lambda x: None if x is None else round(x, 2)
        return {"sku": self.sku, "name": self.name, "mp": self.mp, "sold": self.sold, "returned": self.returned,
                "net_qty": self.net_qty, "revenue": r(self.revenue), "commission": r(self.commission),
                "logistics": r(self.logistics), "cogs": r(self.cogs), "unit_cost": r(self.unit_cost),
                "margin": r(self.margin), "margin_pct": r(self.margin_pct and self.margin_pct * 100),
                "roi_pct": r(self.roi and self.roi * 100), "status": self.status}


def unit_costs(facts: list[Fact]) -> dict[str, float]:
    qty, amount = defaultdict(int), defaultdict(float)
    for f in facts:
        if f.kind == "purchase":
            qty[f.sku] += f.qty
            amount[f.sku] += f.amount
    return {s: amount[s] / qty[s] for s in qty if qty[s]}


def efficiency(facts: list[Fact], names: dict[str, str], by_mp: bool = True) -> list[Row]:
    """Строки отчёта: по артикулу и площадке (by_mp) или по артикулу всего. Сортировка — от худшей маржи."""
    costs = unit_costs(facts)
    rows: dict[tuple[str, str], Row] = {}
    for f in facts:
        if f.kind not in READS:  # остатки и будущие виды фактов модуль не читает
            continue
        key = (f.sku, f.mp if by_mp else "all")
        row = rows.setdefault(key, Row(f.sku, names.get(f.sku, f.sku), key[1], unit_cost=costs.get(f.sku)))
        if f.kind == "sale":
            row.sold += f.qty
            row.revenue += f.amount
        elif f.kind == "return":
            row.returned += f.qty
            row.revenue -= f.amount
        elif f.kind == "commission":
            row.commission += f.amount
        elif f.kind == "logistics":
            row.logistics += f.amount
    for row in rows.values():
        row.cogs = row.net_qty * (row.unit_cost or 0)
    return sorted(rows.values(), key=lambda r: (r.margin, r.sku))


def totals(rows: list[Row]) -> dict:
    t = Row("ИТОГО", "", "all", unit_cost=0)
    for r in rows:
        for k in ("sold", "returned", "revenue", "commission", "logistics", "cogs"):
            setattr(t, k, getattr(t, k) + getattr(r, k))
    d = t.as_dict()
    d["unprofitable"] = sum(1 for r in rows if r.status == "убыток")
    return d
