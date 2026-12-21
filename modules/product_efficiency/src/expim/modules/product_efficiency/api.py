"""Контроллер модуля: только HTTP. Факты читаются через каталог (артикул площадки → наш товар), считает calc."""
import csv
import io
from datetime import date

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import PlainTextResponse

from expim.core.context import Ctx
from expim.core.contracts import MARKETPLACES
from expim.modules.catalog.service import resolve

from . import calc
from .explain import explain


def router(ctx: Ctx) -> APIRouter:
    r = APIRouter(prefix="/api/products", tags=["product_efficiency"])

    def rows(mp, day_from, day_to, by_mp):
        if mp and mp not in MARKETPLACES:
            raise HTTPException(422, f"mp — одно из {MARKETPLACES}")
        facts = resolve(ctx.store.facts(), ctx.store.aliases())  # вся история: FIFO считается по ней
        return calc.efficiency(facts, ctx.store.products(), by_mp, mp, day_from, day_to)

    @r.get("/efficiency")
    def efficiency(mp: str | None = None, day_from: date | None = Query(None, alias="from"),
                   day_to: date | None = Query(None, alias="to"), by_mp: bool = True):
        rs = rows(mp, day_from, day_to, by_mp)
        return {"rows": [x.as_dict() for x in rs], "total": calc.totals(rs)}

    @r.get("/efficiency.csv", response_class=PlainTextResponse)
    def efficiency_csv(mp: str | None = None, by_mp: bool = True):
        """Для Google Таблиц: =IMPORTDATA("<адрес>/api/products/efficiency.csv")."""
        rs = [x.as_dict() for x in rows(mp, None, None, by_mp)]
        buf = io.StringIO()
        if rs:
            w = csv.DictWriter(buf, fieldnames=list(rs[0]))
            w.writeheader()
            w.writerows(rs)
        return buf.getvalue()

    @r.get("/{sku}/explain")
    def why(sku: str, mp: str | None = None):
        found = [x for x in rows(mp, None, None, by_mp=mp is not None) if x.sku == sku]
        if not found:
            raise HTTPException(404, f"артикул {sku} не найден")
        return explain(found[0])

    return r
