"""Хранилище на SQLite: реализация интерфейсов storage. Схема — только из db/migrations/sqlite (не из кода).
В контейнере миграции применяет служба db; api открывает готовую базу (auto_migrate=False) и проверяет схему."""
import json
import os
import sqlite3
from datetime import date
from pathlib import Path

from .contracts import Event, Fact, Listing, Product, Task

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
    SAME = ("day", "kind", "sku", "qty", "amount", "mp", "warehouse")

    def append(self, facts: list[Fact]) -> int:
        """Новых записей. Повтор того же — пропуск; тот же source с другим содержанием — новая версия (правка задним числом)."""
        n = 0
        with self.db:
            for f in facts:
                row = f.row()
                last = self.db.execute("SELECT * FROM facts WHERE source = ? ORDER BY version DESC LIMIT 1", (f.source,)).fetchone()
                if last and all(last[k] == row[k] for k in self.SAME):
                    continue
                self.db.execute("INSERT INTO facts(day,kind,sku,qty,amount,mp,source,warehouse,version) "
                                "VALUES(:day,:kind,:sku,:qty,:amount,:mp,:source,:warehouse,:version)",
                                {**row, "version": last["version"] + 1 if last else 1})
                n += 1
        return n

    def count(self) -> int:
        return self.db.execute("SELECT count(*) FROM facts").fetchone()[0]

    def versions(self, source: str) -> list[dict]:
        return [dict(r) for r in self.db.execute("SELECT * FROM facts WHERE source = ? ORDER BY version", (source,))]

    def facts(self, mp=None, day_from: date | None = None, day_to: date | None = None) -> list[Fact]:
        q, a = "SELECT * FROM facts_current WHERE 1=1", []
        if mp:
            q, a = q + " AND (mp = ? OR kind = 'purchase')", a + [mp]
        if day_from:
            q, a = q + " AND (day >= ? OR kind = 'purchase')", a + [day_from.isoformat()]
        if day_to:
            q, a = q + " AND day <= ?", a + [day_to.isoformat()]
        return [Fact(date.fromisoformat(r["day"]), r["kind"], r["sku"], r["qty"], r["amount"], r["mp"], r["source"], r["warehouse"])
                for r in self.db.execute(q + " ORDER BY day, id", a)]

    # --- FIFO и отчёты на SQL ---
    def replace_allocations(self, rows: list[dict]) -> None:
        with self.db:
            self.db.execute("DELETE FROM fifo_allocations")
            self.db.executemany("INSERT INTO fifo_allocations(sale_source,sale_day,sku,mp,lot_source,lot_day,qty,unit_cost,cost) "
                                "VALUES(:sale_source,:sale_day,:sku,:mp,:lot_source,:lot_day,:qty,:unit_cost,:cost)", rows)

    def sql(self, query: str, params: dict) -> list[dict]:
        """Отчётный запрос (только чтение). Запросы пишутся на переносимом SQL — тот же текст пойдёт в Postgres."""
        return [dict(r) for r in self.db.execute(query, params)]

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

    # --- события и задачи ---
    def add_event(self, e: Event) -> int | None:
        """id нового события; None — такое уже было (тот же key)."""
        with self.db:
            cur = self.db.execute("INSERT OR IGNORE INTO events(kind,key,payload) VALUES(?,?,?)",
                                  (e.kind, e.key, json.dumps(e.payload, ensure_ascii=False)))
        return cur.lastrowid if cur.rowcount else None

    def events(self, limit: int = 100) -> list[dict]:
        return [{**dict(r), "payload": json.loads(r["payload"])}
                for r in self.db.execute("SELECT * FROM events ORDER BY id DESC LIMIT ?", (limit,))]

    def add_task(self, t: Task) -> int:
        with self.db:
            return self.db.execute(
                "INSERT INTO tasks(event_id,parent_id,rule,topic,role,title,sku,payload,results) VALUES(?,?,?,?,?,?,?,?,?)",
                (t.event_id, t.parent_id, t.rule, t.topic, t.role, t.title, t.sku,
                 json.dumps(t.payload, ensure_ascii=False), json.dumps(t.results, ensure_ascii=False))).lastrowid

    def _task(self, r) -> Task:
        d = dict(r)
        d["payload"], d["results"] = json.loads(d["payload"]), json.loads(d["results"])
        return Task(**d)

    def tasks(self, role: str | None = None, status: str | None = None) -> list[Task]:
        q, a = "SELECT * FROM tasks WHERE 1=1", []
        if role:
            q, a = q + " AND role = ?", a + [role]
        if status:
            q, a = q + " AND status = ?", a + [status]
        return [self._task(r) for r in self.db.execute(q + " ORDER BY id", a)]

    def task(self, task_id: int) -> Task | None:
        r = self.db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        return self._task(r) if r else None

    def open_topic(self, topic: str) -> bool:
        return self.db.execute("SELECT 1 FROM tasks WHERE topic = ? AND status = 'open'", (topic,)).fetchone() is not None

    def close_task(self, task_id: int, result: str | None, note: str | None) -> bool:
        with self.db:
            return self.db.execute(
                "UPDATE tasks SET status='done', result=?, note=?, done_at=CURRENT_TIMESTAMP WHERE id=? AND status='open'",
                (result, note, task_id)).rowcount == 1
