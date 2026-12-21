"""Контрактные тесты хранилища: любая реализация storage (сейчас SQLite, потом Postgres) обязана их пройти."""
import sqlite3
from datetime import date

import pytest

from expim.core.contracts import Fact, Listing, Product
from expim.core.sqlite import SqliteStorage, migrate


def F(src, day=1, mp="ozon", kind="sale"):
    return Fact(date(2026, 11, day), kind, "A", 1, 100.0, None if kind == "purchase" else mp, src)


def test_ledger_append_only_and_idempotent(store):
    assert store.append([F("t:1"), F("t:2")]) == 2
    assert store.append([F("t:1")]) == 0, "тот же source — без дубля"
    for sql in ("DELETE FROM facts", "UPDATE facts SET amount = 0"):
        with pytest.raises(Exception, match="только дописывается"):
            store.db.execute(sql)


def test_filters_keep_purchases(store):
    store.append([F("p", day=1, kind="purchase"), F("o", day=10), F("w", day=20, mp="wb")])
    assert {f.source for f in store.facts(mp="wb")} == {"p", "w"}, "закупки нужны любому срезу по площадке"
    assert {f.source for f in store.facts(day_from=date(2026, 11, 15))} == {"p", "w"}
    assert {f.source for f in store.facts(day_to=date(2026, 11, 15))} == {"p", "o"}


def test_listing_link_survives_reload_and_gives_alias(store):
    store.upsert_products([Product("LMP-12", "Лампа")])
    store.upsert_listings([Listing("wb", "210012", "LMP12", "Лампа", ("46",))])
    assert store.aliases() == {}
    assert store.link("wb", "210012", "LMP-12") and not store.link("wb", "nope", "LMP-12")
    store.upsert_listings([Listing("wb", "210012", "LMP12", "Лампа (новое имя)", ("46",))])
    assert store.aliases() == {("wb", "LMP12"): "LMP-12"}, "повторная загрузка карточек не затирает связь"
    assert store.listings("wb")[0].title == "Лампа (новое имя)"


def test_migrations_once_and_schema_required(tmp_path):
    db = sqlite3.connect(str(tmp_path / "x.db"))
    assert migrate(db) and migrate(db) == [], "повторный запуск миграций ничего не делает"
    with pytest.raises(RuntimeError, match="не подготовлена"):
        SqliteStorage(tmp_path / "empty.db", auto_migrate=False)
    assert SqliteStorage(tmp_path / "x.db", auto_migrate=False).count() == 0


def test_stock_fact_keeps_warehouse(store):
    store.append([Fact(date(2026, 11, 30), "stock", "A", 7, 0, "wb", "s:1", "Коледино")])
    assert store.facts()[0].warehouse == "Коледино"


def test_events_once_by_key_and_task_lifecycle(store):
    from expim.core.contracts import Event, Task
    assert store.add_event(Event("x.y", "k1", {"a": 1})) and store.add_event(Event("x.y", "k1", {"a": 2})) is None
    tid = store.add_task(Task(0, "analyst", "t", "A", "r", "r:A:ozon", {"sku": "A"}, ["да", "нет"]))
    assert store.open_topic("r:A:ozon")
    assert store.close_task(tid, "да", "ok") and not store.close_task(tid, "нет", None), "закрыть можно один раз"
    t = store.task(tid)
    assert (t.status, t.result, t.results) == ("done", "да", ["да", "нет"]) and not store.open_topic("r:A:ozon")


def test_backdated_change_is_new_version(store):
    assert store.append([F("s:1")]) == 1
    changed = Fact(date(2026, 11, 1), "sale", "A", 2, 250.0, "ozon", "s:1")  # площадка поправила продажу задним числом
    assert store.append([changed]) == 1 and store.append([changed]) == 0
    assert [(f.qty, f.amount) for f in store.facts()] == [(2, 250.0)], "действует последняя версия"
    assert [v["version"] for v in store.versions("s:1")] == [1, 2], "история сохранена"


def test_report_sql_and_allocations(store):
    store.replace_allocations([{"sale_source": "s", "sale_day": "2026-12-05", "sku": "A", "mp": "ozon", "lot_source": "r",
                                "lot_day": "2026-12-01", "qty": 1, "unit_cost": 800, "cost": 800}])
    assert store.sql("SELECT sum(cost) AS c FROM fifo_allocations WHERE sku = :s", {"s": "A"}) == [{"c": 800}]
