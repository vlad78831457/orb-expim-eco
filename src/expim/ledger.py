"""Журнал фактов: SQLite, только дописывание. Повторный импорт того же файла не дублирует факты (ключ — source)."""
import sqlite3
from datetime import date
from pathlib import Path

from .contracts import Fact, Product

SCHEMA = """
CREATE TABLE IF NOT EXISTS facts (
  id INTEGER PRIMARY KEY,
  day TEXT NOT NULL, kind TEXT NOT NULL, sku TEXT NOT NULL,
  qty INTEGER NOT NULL, amount REAL NOT NULL, mp TEXT, source TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS products (sku TEXT PRIMARY KEY, name TEXT NOT NULL);
CREATE TRIGGER IF NOT EXISTS facts_append_only_u BEFORE UPDATE ON facts
  BEGIN SELECT RAISE(ABORT, 'журнал фактов только дописывается'); END;
CREATE TRIGGER IF NOT EXISTS facts_append_only_d BEFORE DELETE ON facts
  BEGIN SELECT RAISE(ABORT, 'журнал фактов только дописывается'); END;
"""


class Ledger:
    def __init__(self, path: str | Path = ":memory:"):
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def append(self, facts: list[Fact]) -> int:
        """Дописать факты; уже записанные (тот же source) пропускаются. Возвращает число новых."""
        before = self.count()
        with self.db:
            self.db.executemany(
                "INSERT OR IGNORE INTO facts(day,kind,sku,qty,amount,mp,source) "
                "VALUES(:day,:kind,:sku,:qty,:amount,:mp,:source)",
                [f.row() for f in facts],
            )
        return self.count() - before

    def upsert_products(self, products: list[Product]) -> None:
        with self.db:
            self.db.executemany(
                "INSERT INTO products(sku,name) VALUES(?,?) ON CONFLICT(sku) DO UPDATE SET name=excluded.name",
                [(p.sku, p.name) for p in products],
            )

    def count(self) -> int:
        return self.db.execute("SELECT count(*) FROM facts").fetchone()[0]

    def facts(self, mp: str | None = None, day_from: date | None = None, day_to: date | None = None) -> list[Fact]:
        """Факты для модулей. Фильтр mp не трогает закупки: себестоимость общая для всех площадок."""
        q, args = "SELECT * FROM facts WHERE 1=1", []
        if mp:
            q += " AND (mp = ? OR kind = 'purchase')"
            args.append(mp)
        if day_from:
            q += " AND (day >= ? OR kind = 'purchase')"
            args.append(day_from.isoformat())
        if day_to:
            q += " AND day <= ?"
            args.append(day_to.isoformat())
        rows = self.db.execute(q + " ORDER BY day, id", args).fetchall()
        return [Fact(date.fromisoformat(r["day"]), r["kind"], r["sku"], r["qty"], r["amount"], r["mp"], r["source"]) for r in rows]

    def products(self) -> dict[str, str]:
        return {r["sku"]: r["name"] for r in self.db.execute("SELECT sku, name FROM products")}
