from datetime import date

import pytest

from expim.core.contracts import Fact, Listing


def f(**kw):
    base = dict(day=date(2026, 11, 1), kind="sale", sku="A", qty=1, amount=100.0, mp="ozon", source="t:1")
    return Fact(**{**base, **kw})


@pytest.mark.parametrize("bad, msg", [
    (dict(kind="gift"), "неизвестный вид"),
    (dict(mp="avito"), "неизвестный маркетплейс"),
    (dict(amount=-5), "отрицательное"),
    (dict(sku=""), "пустой артикул"),
])
def test_fact_rejects_bad(bad, msg):
    with pytest.raises(ValueError, match=msg):
        f(**bad)


def test_listing_sku_defaults_to_article_and_rejects_bad():
    assert Listing("wb", "1", "LMP12", "Лампа").sku == "LMP12"
    with pytest.raises(ValueError, match="неизвестный маркетплейс"):
        Listing("avito", "1", "A", "x")
    with pytest.raises(ValueError, match="без id"):
        Listing("ozon", "", "A", "x")


def test_event_bus_wakes_handlers_once():
    from expim.core.events import EventBus
    from expim.core.sqlite import SqliteStorage
    bus, seen = EventBus(SqliteStorage()), []
    bus.subscribe(lambda i, e: seen.append(e.key))
    assert bus.emit("a.b", "k", {}) and bus.emit("a.b", "k", {}) is None
    assert seen == ["k"]
