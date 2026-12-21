"""Контроллер задач: только HTTP. Движок подписывается на шину событий при подключении модуля."""
from dataclasses import asdict

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from expim.core import registry
from expim.core.context import Ctx
from expim.core.contracts import ROLES

from .engine import Engine


class Done(BaseModel):
    result: str | None = None
    note: str | None = None


def router(ctx: Ctx) -> APIRouter:
    engine = Engine(ctx.store, ctx.events)
    r = APIRouter(prefix="/api/automation", tags=["automation"])

    @r.get("/tasks")
    def tasks(role: str | None = None, status: str | None = None):
        if role and role not in ROLES:
            raise HTTPException(422, f"role — одна из {sorted(ROLES)}")
        return {"roles": ROLES, "tasks": [asdict(t) for t in ctx.store.tasks(role, status)]}

    @r.post("/tasks/{task_id}/done")
    def done(task_id: int, body: Done):
        try:
            t = engine.done(task_id, body.result, body.note)
        except LookupError as e:
            raise HTTPException(404, str(e))
        except PermissionError as e:
            raise HTTPException(409, str(e))
        except ValueError as e:
            raise HTTPException(422, str(e))
        return {"task": asdict(t), "next": [asdict(x) for x in ctx.store.tasks() if x.parent_id == task_id]}

    @r.get("/rules")
    def rules():
        return engine.rules

    @r.get("/events")
    def events(limit: int = 100):
        return ctx.store.events(limit)

    @r.post("/signals")
    def signals():
        """Опросить модули (склад, эффективность): новые события → задачи. Потом — по расписанию."""
        return registry.signals(ctx)

    return r
