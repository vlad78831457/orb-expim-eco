"""API: сборка приложения. Ядро даёт хранилище и шлюзы; маршруты модулей подключаются из реестра (manifest + api.router).
Здесь только общие маршруты: здоровье, модули, загрузка CSV, синхронизация с площадками."""
import os
import tempfile
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, UploadFile

from expim.core import registry
from expim.core.context import Ctx
from expim.core.sqlite import SqliteStorage
from expim.core.storage import Storage
from expim.gateways.csv_files.loader import load_file
from expim.gateways import json_files
from expim.gateways.mock import FIXTURES
from expim.gateways.registry import gateways
from expim.gateways.sync import sync

DEMO_FROM, DEMO_TO = date(2026, 11, 1), date(2026, 11, 30)
ZADANIE = FIXTURES.parent / "zadanie"


def seed(ctx: Ctx, dataset: str = "zadanie") -> dict:
    """Первый запуск: пустой журнал заполняется тестовыми данными.
    zadanie — данные тестового задания (по умолчанию); demo — ноябрь с мок-шлюзов Ozon и WB (6 товаров, склады)."""
    if dataset == "zadanie":
        products, listings, facts = json_files.read(ZADANIE)
        ctx.store.upsert_products(products)
        ctx.store.upsert_listings(listings)
        return {"facts": ctx.store.append(facts), "signals": registry.signals(ctx)}
    if dataset != "demo":
        raise ValueError(f"EXPIM_DATASET: zadanie или demo, а не {dataset!r}")
    rep = sync(ctx.store, ctx.gateways, DEMO_FROM, DEMO_TO)
    rep["purchases"] = load_file(ctx.store, FIXTURES / "purchases.csv")
    rep["signals"] = registry.signals(ctx)
    return rep


def create_app(store: Storage, gws: dict, first_run_seed: bool = False, dataset: str = "demo") -> FastAPI:
    ctx = Ctx(store, gws)
    app = FastAPI(title="EXPIM — управленческая аналитика (прототип)", version="0.4.0")
    app.state.ctx = ctx
    for r in registry.routers(ctx):  # сначала модули: автоматизация подписывается на события до первых данных
        app.include_router(r)
    if first_run_seed and store.count() == 0:
        seed(ctx, dataset)

    @app.get("/api/health")
    def health():
        return {"ok": True, "facts": store.count(), "gateways": sorted(gws)}

    @app.get("/api/modules")
    def modules():
        return registry.modules()

    @app.post("/api/sync")
    def run_sync(day_from: date = Query(alias="from"), day_to: date = Query(alias="to")):
        """Загрузить карточки и операции с площадок за период. Повтор — без дублей."""
        if day_from > day_to:
            raise HTTPException(422, "from позже to")
        rep = sync(store, gws, day_from, day_to)
        rep["signals"] = registry.signals(ctx)
        return rep

    @app.post("/api/import")
    async def upload(file: UploadFile):
        """Загрузить выгрузку (ozon*.csv, wb*.csv, purchases*.csv). Повтор того же файла — без дублей."""
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d) / Path(file.filename or "x.csv").name
            tmp.write_bytes(await file.read())
            try:
                return {"file": tmp.name, "new_facts": load_file(store, tmp)}
            except ValueError as e:
                raise HTTPException(422, str(e))

    return app


def main() -> FastAPI:
    """Фабрика для uvicorn --factory. База готовится службой db (миграции); здесь только открывается."""
    db = os.environ.get("EXPIM_DB", "/db/expim.db")
    mock = os.environ.get("EXPIM_GATEWAYS", "mock") == "mock"  # демо только на моке: боевые данные не смешиваем с тестовыми
    return create_app(SqliteStorage(db, auto_migrate=False), gateways(), mock and os.environ.get("EXPIM_SEED", "1") == "1",
                      os.environ.get("EXPIM_DATASET", "zadanie"))
