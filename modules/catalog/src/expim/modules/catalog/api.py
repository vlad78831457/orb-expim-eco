"""Контроллер каталога: только HTTP — разобрать запрос, вызвать service, отдать ответ."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from expim.core.context import Ctx

from . import service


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

    return r
