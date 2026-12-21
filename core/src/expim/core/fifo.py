"""FIFO: какие партии закупки ушли в какую продажу. Общий расчёт — им пользуются финансы и эффективность.

Порядок: по дню; в один день сначала поступления, потом продажи, потом возвраты (внутри — в порядке записи).
Продажа берёт товар из самых ранних партий, поступивших не позже дня продажи. Не хватило — недостача: строка без
партии (себестоимость неизвестна) и запись в problems, а не минус на складе.
Возврат кладёт штуки обратно в партии, из которых их продали последними, по той же цене.
Считается всегда с нуля по всем фактам: поступление или правка задним числом сразу меняют себестоимость.
"""
from dataclasses import dataclass, field
from datetime import date

from .contracts import Fact

ORDER = {"purchase": 0, "sale": 1, "return": 2}


@dataclass
class Lot:
    source: str
    day: date
    sku: str
    qty: int
    unit_cost: float
    left: int = 0

    def __post_init__(self):
        self.left = self.qty


@dataclass(frozen=True)
class Alloc:
    """Строка распределения: продажа (или возврат) ← партия. Возврат — отрицательное qty и cost."""
    sale_source: str
    sale_day: date
    sku: str
    mp: str | None
    lot_source: str | None  # None — недостача, партии нет
    lot_day: date | None
    qty: int
    unit_cost: float | None

    @property
    def cost(self) -> float | None:
        return None if self.unit_cost is None else round(self.qty * self.unit_cost, 2)

    def row(self) -> dict:
        return {"sale_source": self.sale_source, "sale_day": self.sale_day.isoformat(), "sku": self.sku, "mp": self.mp,
                "lot_source": self.lot_source, "lot_day": self.lot_day and self.lot_day.isoformat(),
                "qty": self.qty, "unit_cost": self.unit_cost, "cost": self.cost}


@dataclass
class Result:
    allocs: list[Alloc] = field(default_factory=list)
    lots: list[Lot] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)

    def stock(self) -> list[Lot]:
        return [x for x in self.lots if x.left > 0]


def run(facts: list[Fact], upto: date | None = None) -> Result:
    ops = sorted((f for f in facts if f.kind in ORDER and (upto is None or f.day <= upto)),
                 key=lambda f: (f.day, ORDER[f.kind]))  # внутри дня — порядок записи (sorted устойчив)
    res, by_sku = Result(), {}
    sold: dict[tuple[str, str | None], list[tuple[Lot, int]]] = {}  # что продано из каких партий — для возвратов
    for f in ops:
        if f.kind == "purchase":
            if f.qty:
                lot = Lot(f.source, f.day, f.sku, f.qty, f.amount / f.qty)
                res.lots.append(lot)
                by_sku.setdefault(f.sku, []).append(lot)
        elif f.kind == "sale":
            need = f.qty
            for lot in by_sku.get(f.sku, []):
                if need == 0:
                    break
                take = min(need, lot.left)
                if take:
                    lot.left -= take
                    need -= take
                    res.allocs.append(Alloc(f.source, f.day, f.sku, f.mp, lot.source, lot.day, take, lot.unit_cost))
                    sold.setdefault((f.sku, f.mp), []).append((lot, take))
            if need:
                res.allocs.append(Alloc(f.source, f.day, f.sku, f.mp, None, None, need, None))
                res.problems.append(f"{f.day:%d.%m} {f.sku}: продано {f.qty} шт, в партиях на эту дату не хватило {need} шт ({f.source})")
        elif f.kind == "return":
            back, stack = f.qty, sold.get((f.sku, f.mp), [])
            while back and stack:
                lot, q = stack.pop()
                b = min(back, q)
                lot.left += b
                back -= b
                if q > b:
                    stack.append((lot, q - b))
                res.allocs.append(Alloc(f.source, f.day, f.sku, f.mp, lot.source, lot.day, -b, lot.unit_cost))
            if back:
                res.problems.append(f"{f.day:%d.%m} {f.sku}: возврат {back} шт без продажи ({f.source})")
    return res


def cogs(res: Result, day_from: date | None = None, day_to: date | None = None) -> dict[tuple[str, str | None], float | None]:
    """Себестоимость продаж (минус возвраты) периода по (товар, площадка). None — была недостача, себестоимость неполная."""
    out: dict = {}
    for a in res.allocs:
        if (day_from and a.sale_day < day_from) or (day_to and a.sale_day > day_to):
            continue
        k = (a.sku, a.mp)
        if a.cost is None or out.get(k, 0) is None:
            out[k] = None
        else:
            out[k] = round(out.get(k, 0) + a.cost, 2)
    return out
