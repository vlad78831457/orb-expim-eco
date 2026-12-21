"""Хранилище на SQLite: реализация интерфейсов storage. Схема — только из db/migrations/sqlite (не из кода).
В контейнере миграции применяет служба db; api открывает готовую базу (auto_migrate=False) и проверяет схему."""
import json
import os
import sqlite3
from datetime import date
from pathlib import Path

from .contracts import Fact, Listing, Product

MIGRATIONS = Path(os.environ.get("EXPIM_MIGRATIONS") or Path(__file__).resolve().parents[4] / "db" / "migrations" / "sqlite")


def migrate(db: sqlite3.Connection, folder: Path = MIGRATIONS) -> list[str]:
    """Применить новые миграции по порядку имён; повторный запуск ничего не делает. Возвращает применённые."""
    db.execute("CREATE TABLE IF NOT EXISTS schema_migrations (name TEXT PRIMARY KEY, applied_at TEXT DEFAULT CURRENT_TIMESTAMP)")
    done = {r[0] for r in db.execute("SELECT name FROM schema_migrations")}
    applied = []
    for f in sorted(folder.glob("*.sql")):
        if f.name not in done:
            with db:
                db.executescript(f.read_text(encoding="utf-8"))
                db.execute("INSERT INTO schema_migrations(name) VALUES (?)", (f.name,))
            applied.append(f.name)
    return applied


class SqliteStorage:
    def __init__(self, path: str | Path = ":memory:", auto_migrate: bool = True):
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        if auto_migrate:
            migrate(self.db)
        elif not self.db.execute("SELECT 1 FROM sqlite_master WHERE name = 'facts'").fetchone():
            raise RuntimeError(f"база {path} не подготовлена: сначала миграции (служба db, make db)")

    # --- факты (журнал) ---
    def append(self, facts: list[Fact]) -> int:
        before = self.count()
        with self.db:
            self.db.executemany(
                "INSERT OR IGNORE INTO facts(day,kind,sku,qty,amount,mp,source) VALUES(:day,:kind,:sku,:qty,:amount,:mp,:source)",
                [f.row() for f in facts])
        return self.count() - before

    def count(self) -> int:
        return self.db.execute("SELECT count(*) FROM facts").fetchone()[0]

    def facts(self, mp=None, day_from: date | None = None, day_to: date | None = None) -> list[Fact]:
        q, a = "SELECT * FROM facts WHERE 1=1", []
        if mp:
            q, a = q + " AND (mp = ? OR kind = 'purchase')", a + [mp]
        if day_from:
            q, a = q + " AND (day >= ? OR kind = 'purchase')", a + [day_from.isoformat()]
        if day_to:
            q, a = q + " AND day <= ?", a + [day_to.isoformat()]
        return [Fact(date.fromisoformat(r["day"]), r["kind"], r["sku"], r["qty"], r["amount"], r["mp"], r["source"])
                for r in self.db.execute(q + " ORDER BY day, id", a)]

    # --- справочник ---
    def upsert_products(self, products: list[Product]) -> None:
        with self.db:
            self.db.executemany("INSERT INTO products(sku,name) VALUES(?,?) ON CONFLICT(sku) DO UPDATE SET name=excluded.name",
                                [(p.sku, p.name) for p in products])

    def products(self) -> dict[str, str]:
        return {r["sku"]: r["name"] for r in self.db.execute("SELECT sku, name FROM products")}

    def upsert_listings(self, listings: list[Listing]) -> int:
        """Карточки с площадки. Связь с нашим товаром (sku) при повторной загрузке не затирается."""
        with self.db:
            cur = self.db.executemany(
                "INSERT INTO listings(mp,mp_id,article,title,barcodes,sku) VALUES(?,?,?,?,?,?) "
                "ON CONFLICT(mp,mp_id) DO UPDATE SET article=excluded.article, title=excluded.title, barcodes=excluded.barcodes",
                [(x.mp, x.mp_id, x.article, x.title, json.dumps(list(x.barcodes)), x.sku) for x in listings])
        return cur.rowcount

    def listings(self, mp=None) -> list[Listing]:
        q, a = "SELECT * FROM listings", []
        if mp:
            q, a = q + " WHERE mp = ?", [mp]
        return [Listing(r["mp"], r["mp_id"], r["article"], r["title"], tuple(json.loads(r["barcodes"])), r["sku"])
                for r in self.db.execute(q + " ORDER BY mp, article", a)]

    def link(self, mp: str, mp_id: str, sku: str) -> bool:
        with self.db:
            return self.db.execute("UPDATE listings SET sku = ? WHERE mp = ? AND mp_id = ?", (sku, mp, mp_id)).rowcount == 1

    def aliases(self) -> dict[tuple[str, str], str]:
        """(площадка, артикул на площадке) → наш товар, где они различаются."""
        return {(r["mp"], r["article"]): r["sku"] for r in self.db.execute("SELECT mp, article, sku FROM listings WHERE sku <> article")}
