from datetime import date

import pytest

from expim.contracts import Fact
from expim.ledger import Ledger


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


def test_ledger_append_only_and_idempotent():
    led = Ledger()
    assert led.append([f(), f(source="t:2")]) == 2
    assert led.append([f()]) == 0, "тот же source — без дубля"
    with pytest.raises(Exception, match="только дописывается"):
        led.db.execute("DELETE FROM facts")
    with pytest.raises(Exception, match="только дописывается"):
        led.db.execute("UPDATE facts SET amount = 0")
