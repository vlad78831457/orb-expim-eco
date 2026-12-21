import pytest

from expim.core.events import EventBus
from expim.modules.automation.engine import Engine, check_rules, load_rules


@pytest.fixture
def eng(store):
    return Engine(store, EventBus(store))


def titles(store, **kw):
    return {t.role: t.title for t in store.tasks(**kw)}


def test_director_chain_new_product(eng, store):
    """Новый товар → аналитику «следить», продажнику «выложить»; аналитик решил «докупить» → закупщику; «поменять SEO» → продажнику."""
    eng.bus.emit("catalog.new_product", "np:X", {"sku": "X", "name": "Ёлка", "missing": "ozon, wb"})
    t = titles(store)
    assert set(t) == {"analyst", "sales"} and "Выложить Ёлка (X) на площадки: ozon, wb" == t["sales"]
    watch = next(x for x in store.tasks(role="analyst"))
    nxt = eng.done(watch.id, "докупить", "200 шт к праздникам")
    assert nxt.status == "done"
    buyer = store.tasks(role="buyer")[0]
    assert buyer.title == "Докупить Ёлка (X) — 200 шт к праздникам" and buyer.parent_id == watch.id


def test_analyst_seo_goes_to_sales(eng, store):
    eng.bus.emit("efficiency.loss", "l:A", {"sku": "A", "name": "Коврик", "mp": "wb", "margin": -900})
    a = store.tasks(role="analyst")[0]
    assert a.title == "Коврик на wb в убытке -900 ₽ — разобрать"
    eng.done(a.id, "поменять SEO")
    assert [x.title for x in store.tasks(role="sales")] == ["Поменять SEO карточки Коврик (A) на wb"]


def test_running_out_reorder_qty_to_buyer(eng, store):
    eng.bus.emit("inventory.running_out", "r:K", {"sku": "K", "name": "Чайник", "mp": "ozon", "stock": 12,
                                                  "days_text": "6 дн", "reorder_qty": 78})
    a = store.tasks(role="analyst")[0]
    eng.done(a.id, "докупить")
    assert store.tasks(role="buyer")[0].title == "Докупить Чайник (K): 78 шт"


def test_no_duplicate_open_task_on_repeat_signal(eng, store):
    p = {"sku": "K", "name": "Чайник", "mp": "ozon", "stock": 12, "days_text": "6 дн", "reorder_qty": 78}
    eng.bus.emit("inventory.running_out", "r:K:28", p)
    eng.bus.emit("inventory.running_out", "r:K:29", p)  # новый день, то же самое
    assert len(store.tasks(role="analyst")) == 1


def test_done_guards(eng, store):
    eng.bus.emit("catalog.new_product", "np:Y", {"sku": "Y", "name": "y"})
    a, s = store.tasks(role="analyst")[0], store.tasks(role="sales")[0]
    with pytest.raises(ValueError, match="одно из"):
        eng.done(a.id, "уволить")
    with pytest.raises(ValueError, match="нет вариантов"):
        eng.done(s.id, "докупить")
    eng.done(s.id)
    with pytest.raises(PermissionError):
        eng.done(s.id)
    with pytest.raises(LookupError):
        eng.done(999)
    assert store.tasks(role="buyer") == [], "без итога «докупить» закупщику ничего"


def test_rules_file_valid_and_bad_rules_caught():
    assert check_rules(load_rules()) == []
    bad = [{"id": "a", "on": "x", "role": "boss", "title": "{price}"}, {"id": "a", "on": "x", "role": "sales", "title": ""}]
    errs = check_rules(bad)
    assert any("роль boss" in e for e in errs) and any("{price}" in e for e in errs) and any("повтор id" in e for e in errs)
