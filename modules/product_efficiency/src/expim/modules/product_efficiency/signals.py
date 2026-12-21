"""Сигналы эффективности для автоматизации: товар на площадке в убытке."""
from expim.core.context import Ctx
from expim.modules.catalog.service import resolve

from . import calc


def emit(ctx: Ctx) -> int:
    facts = ctx.store.facts()
    last = max((f.day for f in facts if f.kind == "sale"), default=None)
    n = 0
    for r in calc.efficiency(resolve(facts, ctx.store.aliases()), ctx.store.products()):
        if r.status == "убыток":
            n += ctx.events.emit("efficiency.loss", f"efficiency.loss:{r.sku}:{r.mp}:{last}",
                                 {"sku": r.sku, "name": r.name, "mp": r.mp, "margin": round(r.margin)}) is not None
    return n
