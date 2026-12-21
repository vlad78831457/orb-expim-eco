"""Юнит-экономика по артикулу. Чистые функции: факты на входе, строки отчёта на выходе — без I/O.

Себестоимость — FIFO (core/fifo.py): партии закупки уходят в продажи по порядку поступления.
"""
from dataclasses import dataclass
from datetime import date

from expim.core import fifo
from expim.core.contracts import Fact

LOW_MARGIN = 0.10  # ниже 10 % маржи к выручке — «низкая»
READS = ("sale", "return", "commission", "logistics", "ads")  # остатки (stock) и будущие виды фактов — не читает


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
    ads: float = 0.0
    cogs: float = 0.0
    unit_cost: float | None = None

    @property
    def net_qty(self) -> int:
        return self.sold - self.returned

    @property
    def margin(self) -> float:
        return self.revenue - self.commission - self.logistics - self.ads - self.cogs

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
                "logistics": r(self.logistics), "ads": r(self.ads), "cogs": r(self.cogs), "unit_cost": r(self.unit_cost),
                "margin": r(self.margin), "margin_pct": r(self.margin_pct and self.margin_pct * 100),
                "roi_pct": r(self.roi and self.roi * 100), "status": self.status}


def efficiency(facts: list[Fact], names: dict[str, str], by_mp: bool = True, mp: str | None = None,
               day_from: date | None = None, day_to: date | None = None) -> list[Row]:
    """Строки отчёта: по товару и площадке (by_mp) или по товару всего. Сортировка — от худшей маржи.
    facts — вся история (FIFO считается по ней); в строки идут операции периода и площадки mp."""
    cogs = fifo.cogs(fifo.run(facts, upto=day_to), day_from, day_to)
    rows: dict[tuple[str, str], Row] = {}
    for f in facts:
        if f.kind not in READS or (mp and f.mp != mp) or (day_from and f.day < day_from) or (day_to and f.day > day_to):
            continue  # остатки и будущие виды фактов модуль не читает
        key = (f.sku, f.mp if by_mp else "all")
        row = rows.setdefault(key, Row(f.sku, names.get(f.sku, f.sku), key[1]))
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
        elif f.kind == "ads":
            row.ads += f.amount
    for (sku, m), row in rows.items():
        parts = [v for (s, x), v in cogs.items() if s == sku and (m == "all" or x == m)]
        if any(v is None for v in parts):
            row.cogs, row.unit_cost = 0.0, None
        else:
            row.cogs = round(sum(parts), 2)
            row.unit_cost = row.cogs / row.net_qty if row.net_qty else 0.0
    return sorted(rows.values(), key=lambda r: (r.margin, r.sku))


def totals(rows: list[Row]) -> dict:
    t = Row("ИТОГО", "", "all", unit_cost=0)
    for r in rows:
        for k in ("sold", "returned", "revenue", "commission", "logistics", "ads", "cogs"):
            setattr(t, k, getattr(t, k) + getattr(r, k))
    d = t.as_dict()
    d["unprofitable"] = sum(1 for r in rows if r.status == "убыток")
    return d
