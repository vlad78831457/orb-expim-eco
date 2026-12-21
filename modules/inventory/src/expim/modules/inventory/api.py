"""Контроллер склада: только HTTP."""
from datetime import date

from fastapi import APIRouter, HTTPException, Query

from expim.core.context import Ctx
from expim.core.contracts import MARKETPLACES
from expim.modules.catalog.service import resolve

from .calc import inventory


def router(ctx: Ctx) -> APIRouter:
    r = APIRouter(prefix="/api/inventory", tags=["inventory"])

    @r.get("")
    def stock(mp: str | None = None, as_of: date | None = Query(None, alias="as_of")):
        if mp and mp not in MARKETPLACES:
            raise HTTPException(422, f"mp — одно из {MARKETPLACES}")
        rows = inventory(resolve(ctx.store.facts(mp), ctx.store.aliases()), ctx.store.products(), as_of)
        return {"rows": [x.as_dict() for x in rows],
                "total": {"stock": sum(x.stock for x in rows), "value": round(sum(x.stock_value or 0 for x in rows), 2),
                          "running_out": sum(x.status in ("кончается", "нет в наличии") for x in rows),
                          "overstock": sum(x.status == "залежался" for x in rows)}}

    return r
