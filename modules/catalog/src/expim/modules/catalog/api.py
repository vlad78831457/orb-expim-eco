"""Контроллер каталога: только HTTP — разобрать запрос, вызвать service, отдать ответ."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from expim.core.context import Ctx
from expim.core.contracts import MARKETPLACES, Product

from . import service


class NewProduct(BaseModel):
    sku: str = Field(min_length=1)
    name: str = Field(min_length=1)


class Link(BaseModel):
    mp: str
    mp_id: str
    sku: str


def purchased(ctx: Ctx) -> set[str]:
    return {f.sku for f in ctx.store.facts() if f.kind == "purchase"}


def router(ctx: Ctx) -> APIRouter:
    r = APIRouter(prefix="/api/catalog", tags=["catalog"])

    @r.get("")
    def catalog():
        return service.overview(ctx.store.listings(), ctx.store.products())

    @r.get("/issues")
    def issues():
        return service.issues(ctx.store.listings(), purchased(ctx))

    @r.post("/link")
    def link(body: Link):
        if body.sku not in ctx.store.products():
            raise HTTPException(422, f"нет товара {body.sku}")
        if not ctx.store.link(body.mp, body.mp_id, body.sku):
            raise HTTPException(404, f"нет карточки {body.mp}:{body.mp_id}")
        return {"ok": True}


    @r.post("/products", status_code=201)
    def new_product(body: NewProduct):
        """Завести новый товар. Событие catalog.new_product — автоматизация раздаст задачи (аналитику, продажнику)."""
        if body.sku in ctx.store.products():
            raise HTTPException(409, f"товар {body.sku} уже есть")
        ctx.store.upsert_products([Product(body.sku, body.name)])
        on = {x.mp for x in ctx.store.listings() if x.sku == body.sku}
        missing = [mp for mp in MARKETPLACES if mp not in on]
        ctx.events.emit("catalog.new_product", f"catalog.new_product:{body.sku}",
                        {"sku": body.sku, "name": body.name, "missing_on": missing, "missing": ", ".join(missing)})
        return {"sku": body.sku, "missing_on": missing}
    return r
