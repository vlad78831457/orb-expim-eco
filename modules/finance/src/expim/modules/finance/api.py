"""Контроллер финансов: только HTTP. Ввод операции — факт в журнал; сводка пересчитывается при каждом запросе."""
import uuid
from datetime import date

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from expim.core.context import Ctx
from expim.core.contracts import MARKETPLACES, Fact, Product

from . import report


class Receipt(BaseModel):
    day: date
    sku: str = Field(min_length=1)
    name: str | None = None
    qty: int = Field(gt=0)
    price: float = Field(ge=0)


class Sale(BaseModel):
    day: date
    mp: str
    sku: str = Field(min_length=1)
    qty: int = Field(gt=0)
    price: float = Field(ge=0)
    commission: float = Field(0, ge=0)
    logistics: float = Field(0, ge=0)
    ads: float = Field(0, ge=0)


def router(ctx: Ctx) -> APIRouter:
    r = APIRouter(prefix="/api/finance", tags=["finance"])

    def check_mp(mp):
        if mp and mp not in MARKETPLACES:
            raise HTTPException(422, f"mp — одно из {MARKETPLACES}")

    @r.get("/summary")
    def summary(mp: str | None = None, day_from: date | None = Query(None, alias="from"), day_to: date | None = Query(None, alias="to")):
        check_mp(mp)
        if day_from and day_to and day_from > day_to:
            raise HTTPException(422, "from позже to")
        return report.summary(ctx.store, day_from, day_to, mp)

    @r.get("/detail")
    def detail(sku: str | None = None, mp: str | None = None,
               day_from: date | None = Query(None, alias="from"), day_to: date | None = Query(None, alias="to")):
        check_mp(mp)
        return report.detail(ctx.store, sku, mp, day_from, day_to)

    @r.get("/operations")
    def operations(day_from: date | None = Query(None, alias="from"), day_to: date | None = Query(None, alias="to")):
        return report.operations(ctx.store, day_from, day_to)

    @r.post("/receipts", status_code=201)
    def receipt(b: Receipt):
        if b.sku not in ctx.store.products():
            if not b.name:
                raise HTTPException(422, f"нового товара {b.sku} нет — укажите name")
            ctx.store.upsert_products([Product(b.sku, b.name)])
        ctx.store.append([Fact(b.day, "purchase", b.sku, b.qty, round(b.qty * b.price, 2), None, f"manual:receipt:{uuid.uuid4().hex[:8]}")])
        return report.summary(ctx.store, None, None, None)["total"]

    @r.post("/sales", status_code=201)
    def sale(b: Sale):
        check_mp(b.mp)
        if b.sku not in ctx.store.products():
            raise HTTPException(422, f"нет товара {b.sku}")
        src = f"manual:sale:{uuid.uuid4().hex[:8]}"
        facts = [Fact(b.day, "sale", b.sku, b.qty, round(b.qty * b.price, 2), b.mp, src)]
        facts += [Fact(b.day, k, b.sku, 0, v, b.mp, f"{src}#{k}") for k, v in
                  (("commission", b.commission), ("logistics", b.logistics), ("ads", b.ads)) if v]
        ctx.store.append(facts)
        return report.summary(ctx.store, None, None, None)["total"]

    @r.get("/report.sql", response_class=PlainTextResponse)
    def sql():
        """Текст SQL-запроса, по которому строится отчёт прибыли."""
        return report.SQL

    return r
