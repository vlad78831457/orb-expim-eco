"""Единая модель данных — договор между источниками и модулями.

Любой источник (Ozon, WB, закупки, позже 1С/склад) приводится к фактам этого вида; модули знают только его.
"""
from dataclasses import dataclass, asdict
from datetime import date

MARKETPLACES = ("ozon", "wb")

# Виды фактов. Новый вид — добавить сюда и в адаптер; старые модули его просто не читают.
KINDS = {
    "sale": "продажа: qty штук, amount — выручка, руб",
    "return": "возврат: qty штук, amount — возвращённая выручка, руб",
    "commission": "комиссия маркетплейса, руб",
    "logistics": "логистика и доставка, руб",
    "purchase": "закупка: qty штук, amount — сумма закупки, руб",
}


@dataclass(frozen=True)
class Fact:
    day: date
    kind: str
    sku: str
    qty: int
    amount: float
    mp: str | None  # маркетплейс; у закупки — None
    source: str  # откуда факт: файл и строка — для трассировки

    def __post_init__(self):
        if self.kind not in KINDS:
            raise ValueError(f"неизвестный вид факта: {self.kind}")
        if self.mp is not None and self.mp not in MARKETPLACES:
            raise ValueError(f"неизвестный маркетплейс: {self.mp}")
        if self.qty < 0 or self.amount < 0:
            raise ValueError(f"отрицательное значение в {self.source}: знак задаёт вид факта")
        if not self.sku:
            raise ValueError(f"пустой артикул в {self.source}")

    def row(self) -> dict:
        d = asdict(self)
        d["day"] = self.day.isoformat()
        return d


@dataclass(frozen=True)
class Product:
    sku: str
    name: str
