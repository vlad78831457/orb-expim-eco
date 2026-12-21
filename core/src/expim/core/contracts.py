"""Общие данные — договор между шлюзами и модулями. Меняется только миграцией (core/bsa).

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
    "stock": "остаток на складе на день: qty штук (снимок, не движение); warehouse — склад",
    "ads": "реклама и продвижение, руб",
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
    warehouse: str | None = None  # склад (остаток); миграция 003 — расширение, старые факты без склада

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


@dataclass(frozen=True)
class Listing:
    """Карточка товара на площадке: id площадки, артикул продавца на площадке и наш товар (sku).
    sku по умолчанию = артикул; модуль catalog связывает карточку с другим товаром (например, по штрихкоду)."""
    mp: str
    mp_id: str  # Ozon — sku площадки (число строкой), WB — nmID
    article: str  # артикул продавца на площадке (offer_id Ozon, vendorCode WB)
    title: str
    barcodes: tuple[str, ...] = ()
    sku: str = ""

    def __post_init__(self):
        if self.mp not in MARKETPLACES:
            raise ValueError(f"неизвестный маркетплейс: {self.mp}")
        if not self.mp_id or not self.article:
            raise ValueError(f"карточка без id или артикула: {self}")
        if not self.sku:
            object.__setattr__(self, "sku", self.article)


ROLES = {"analyst": "аналитик", "sales": "продажник", "buyer": "закупщик"}


@dataclass(frozen=True)
class Event:
    """Событие: что случилось в данных или в работе. key — один раз (повтор сигнала не плодит события)."""
    kind: str  # <модуль>.<что>: catalog.new_product, inventory.running_out, task.done …
    key: str
    payload: dict


@dataclass
class Task:
    id: int
    role: str
    title: str
    sku: str | None
    rule: str
    topic: str  # одна открытая задача на тему: повтор сигнала не плодит задачи
    payload: dict
    results: list[str]  # варианты закрытия; пусто — просто «готово»
    status: str = "open"
    result: str | None = None
    note: str | None = None
    parent_id: int | None = None
    event_id: int | None = None
    created_at: str | None = None
    done_at: str | None = None
