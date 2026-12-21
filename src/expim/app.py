"""HTTP API и страница. Ядро (журнал, реестр модулей) + роутер модуля «Эффективность товаров»."""
import csv
import io
import os
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, PlainTextResponse

from . import modules
from .contracts import MARKETPLACES
from .ledger import Ledger
from .loader import load_dir, load_file
from .modules.product_efficiency import calc
from .modules.product_efficiency.explain import explain

WEB = Path(__file__).parent / "web"


def create_app(db: str = ":memory:", seed: str | None = None) -> FastAPI:
    ledger = Ledger(db)
    if seed and ledger.count() == 0:  # первый запуск — демо-данные, повторный — журнал как есть
        load_dir(ledger, seed)
    app = FastAPI(title="EXPIM — управленческая аналитика (прототип)", version="0.1.0")
    app.state.ledger = ledger

    def rows(mp: str | None, day_from: date | None, day_to: date | None, by_mp: bool):
        if mp and mp not in MARKETPLACES:
            raise HTTPException(422, f"mp — одно из {MARKETPLACES}")
        return calc.efficiency(ledger.facts(mp, day_from, day_to), ledger.products(), by_mp=by_mp)

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(WEB / "index.html")

    @app.get("/api/health")
    def health():
        return {"ok": True, "facts": ledger.count()}

    @app.get("/api/modules")
    def list_modules():
        return modules.manifests()

    @app.get("/api/products/efficiency")
    def efficiency(mp: str | None = None, day_from: date | None = Query(None, alias="from"),
                   day_to: date | None = Query(None, alias="to"), by_mp: bool = True):
        rs = rows(mp, day_from, day_to, by_mp)
        return {"rows": [r.as_dict() for r in rs], "total": calc.totals(rs)}

    @app.get("/api/products/efficiency.csv", response_class=PlainTextResponse)
    def efficiency_csv(mp: str | None = None, by_mp: bool = True):
        """Для Google Таблиц: =IMPORTDATA("<адрес>/api/products/efficiency.csv")."""
        rs = [r.as_dict() for r in rows(mp, None, None, by_mp)]
        buf = io.StringIO()
        if rs:
            w = csv.DictWriter(buf, fieldnames=list(rs[0]))
            w.writeheader()
            w.writerows(rs)
        return buf.getvalue()

    @app.get("/api/products/{sku}/explain")
    def why(sku: str, mp: str | None = None):
        found = [r for r in rows(mp, None, None, by_mp=mp is not None) if r.sku == sku]
        if not found:
            raise HTTPException(404, f"артикул {sku} не найден")
        return explain(found[0])

    @app.post("/api/import")
    async def upload(file: UploadFile):
        """Загрузить выгрузку (ozon*.csv, wb*.csv, purchases*.csv). Повтор того же файла — без дублей."""
        tmp = Path(os.environ.get("EXPIM_UPLOADS", "/tmp")) / Path(file.filename or "x.csv").name
        tmp.write_bytes(await file.read())
        try:
            return {"file": tmp.name, "new_facts": load_file(ledger, tmp)}
        except ValueError as e:
            raise HTTPException(422, str(e))

    return app


def main() -> FastAPI:
    """Фабрика для uvicorn --factory: база и демо — из окружения (Dockerfile)."""
    db = os.environ.get("EXPIM_DB", ":memory:")
    if db != ":memory:":
        Path(db).parent.mkdir(parents=True, exist_ok=True)
    return create_app(db, os.environ.get("EXPIM_SEED"))
