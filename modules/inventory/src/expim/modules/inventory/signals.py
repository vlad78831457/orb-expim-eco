"""Сигналы склада для автоматизации: кончается, залежался. Ключ — товар, площадка и день снимка: повтор в тот же день — не новое событие."""
from expim.core.context import Ctx
from expim.modules.catalog.service import resolve

from .calc import inventory


def emit(ctx: Ctx) -> int:
    rows = inventory(resolve(ctx.store.facts(), ctx.store.aliases()), ctx.store.products())
    snaps = [f.day for f in ctx.store.facts() if f.kind == "stock"]
    as_of = max(snaps).isoformat() if snaps else ""
    n = 0
    for r in rows:
        kind = {"кончается": "inventory.running_out", "нет в наличии": "inventory.running_out",
                "залежался": "inventory.overstock"}.get(r.status)
        if kind:
            days = "без продаж" if r.days_left is None else f"{r.days_left:g} дн"
            n += ctx.events.emit(kind, f"{kind}:{r.sku}:{r.mp}:{as_of}",
                                 {"sku": r.sku, "name": r.name, "mp": r.mp, "stock": r.stock, "days_left": r.days_left,
                                  "days_text": days, "reorder_qty": r.reorder_qty}) is not None
    return n
